#!/usr/bin/env python3
# Copyright (c) 2025 by Brockmann Consult GmbH
# Permissions are hereby granted under the terms of the MIT License:
# https://opensource.org/licenses/MIT.

import os
import unittest
from unittest.mock import MagicMock, call, patch

import xarray
import xarray as xr

from deep_code.utils.helper import get_osc_status, open_dataset, serialize


def make_dummy_dataset():
    """Create a simple xarray.Dataset for testing."""
    return xr.Dataset(
        coords={"time": [0, 1, 2]}, data_vars={"x": (("time",), [10, 20, 30])}
    )


class TestOpenDataset(unittest.TestCase):
    @patch("deep_code.utils.helper.logging.getLogger")
    @patch("deep_code.utils.helper.new_data_store")
    def test_success_v2_store(self, mock_new_store, mock_get_logger):
        """Should open dataset with the v2 store on first try."""
        dummy = make_dummy_dataset()
        mock_store = MagicMock()
        mock_store.open_data.return_value = dummy
        mock_new_store.return_value = mock_store
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        result = open_dataset("test-id")

        self.assertIs(result, dummy)
        mock_new_store.assert_called_once_with(
            "file", root="bucket", storage_options={}
        )
        mock_logger.info.assert_any_call(
            "Attempting to open dataset 'test-id' with configuration: Team Storage DeepESDL v2"
        )
        mock_logger.info.assert_any_call(
            "Successfully opened dataset 'test-id' with configuration: Team Storage DeepESDL v2"
        )

    @patch("deep_code.utils.helper.new_data_store")
    @patch("deep_code.utils.helper.logging.getLogger")
    def test_open_dataset_success_authenticated_store(
        self, mock_get_logger, mock_new_store
    ):
        """Test fallback to v1 when the v2 store fails."""
        mock_store = MagicMock()
        mock_new_store.side_effect = [Exception("v2 store failure"), mock_store]
        mock_store.open_data.return_value = make_dummy_dataset()

        with patch.dict(
            os.environ,
            {
                "S3_USER_STORAGE_BUCKET": "mock-bucket",
                "S3_USER_STORAGE_KEY": "mock-key",
                "S3_USER_STORAGE_SECRET": "mock-secret",
            },
        ):
            ds = open_dataset("my-id", logger=mock_get_logger())

        self.assertIsInstance(ds, xarray.Dataset)

        # And new_data_store should have been called twice with exactly these params
        expected_calls = [
            call("file", root="bucket", storage_options={}),
            call(
                "s3",
                root="mock-bucket",
                storage_options={
                    "anon": False,
                    "key": "mock-key",
                    "secret": "mock-secret",
                },
            ),
        ]
        mock_new_store.assert_has_calls(expected_calls, any_order=False)

        # And the logger should have info about both attempts
        logger = mock_get_logger()
        logger.info.assert_any_call(
            "Attempting to open dataset 'my-id' with configuration: Team Storage DeepESDL v2"
        )
        logger.info.assert_any_call(
            "Attempting to open dataset 'my-id' with configuration: Team Storage DeepESDL v1"
        )
        logger.info.assert_any_call(
            "Successfully opened dataset 'my-id' with configuration: Team Storage DeepESDL v1"
        )

    @patch("deep_code.utils.helper.new_data_store")
    def test_falls_back_to_public_store(self, mock_new_store):
        dummy = make_dummy_dataset()
        mock_store = MagicMock()
        mock_store.open_data.return_value = dummy
        mock_new_store.side_effect = [
            OSError("v2 failed"),
            OSError("v1 failed"),
            mock_store,
        ]

        with patch.dict(os.environ, {}, clear=True):
            result = open_dataset("test-id", calc_filesizes=False)

        self.assertIs(result, dummy)
        self.assertEqual(
            mock_new_store.call_args_list,
            [
                call("file", root="bucket", storage_options={}),
                call("s3", root="deep-esdl-public", storage_options={"anon": False}),
                call("s3", root="deep-esdl-public", storage_options={"anon": True}),
            ],
        )

    @patch("deep_code.utils.helper.logging.getLogger")
    @patch("deep_code.utils.helper.new_data_store")
    def test_all_stores_fail_raises(self, mock_new_store, mock_get_logger):
        """Should raise ValueError if all stores fail."""
        mock_new_store.side_effect = Exception("fail")
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        with self.assertRaises(ValueError) as ctx:
            open_dataset("test-id")
        msg = str(ctx.exception)
        self.assertIn(
            "Tried configurations: Team Storage DeepESDL v2, "
            "Team Storage DeepESDL v1, Public store",
            msg,
        )
        self.assertIn("Last error: fail", msg)

    @patch("deep_code.utils.helper.logging.getLogger")
    @patch("deep_code.utils.helper.new_data_store")
    def test_with_custom_configs(self, mock_new_store, mock_get_logger):
        """Should use provided storage_configs instead of defaults."""
        dummy = make_dummy_dataset()
        mock_store = MagicMock()
        mock_store.open_data.return_value = dummy
        mock_new_store.return_value = mock_store
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        custom_cfgs = [
            {
                "description": "Local store",
                "params": {"storage_type": "file", "root": ".", "storage_options": {}},
            }
        ]

        result = open_dataset("test-id", storage_configs=custom_cfgs)

        self.assertIs(result, dummy)
        mock_new_store.assert_called_once_with("file", root=".", storage_options={})
        mock_logger.info.assert_any_call(
            "Attempting to open dataset 'test-id' with configuration: Local store"
        )
        mock_logger.info.assert_any_call(
            "Successfully opened dataset 'test-id' with configuration: Local store"
        )

    @patch("deep_code.utils.helper.logging.getLogger")
    @patch("deep_code.utils.helper.new_data_store")
    def test_uses_provided_logger(self, mock_new_store, mock_get_logger):
        """Should use the logger provided by the caller."""
        dummy = make_dummy_dataset()
        mock_store = MagicMock()
        mock_store.open_data.return_value = dummy
        mock_new_store.return_value = mock_store
        custom_logger = MagicMock()
        mock_get_logger.side_effect = AssertionError("getLogger should not be used")

        result = open_dataset("test-id", logger=custom_logger)

        self.assertIs(result, dummy)
        custom_logger.info.assert_any_call(
            "Attempting to open dataset 'test-id' with configuration: Team Storage DeepESDL v2"
        )
        custom_logger.info.assert_any_call(
            "Successfully opened dataset 'test-id' with configuration: Team Storage DeepESDL v2"
        )

    @patch("deep_code.utils.helper.new_data_store")
    @patch("deep_code.utils.helper.xr.open_zarr")
    def test_https_url_opens_consolidated_zarr(self, mock_open_zarr, mock_new_store):
        """An https:// dataset_id is opened directly, not through the S3 stores."""
        dummy = make_dummy_dataset()
        mock_open_zarr.return_value = dummy
        url = "https://eoresults.esa.int/d/col/1940/01/01/item/cube.zarr/"

        result = open_dataset(url, calc_filesizes=False)

        self.assertIs(result, dummy)
        mock_open_zarr.assert_called_once_with(url.rstrip("/"), consolidated=True)
        mock_new_store.assert_not_called()

    @patch("deep_code.utils.helper.xr.open_zarr")
    def test_https_url_with_filesizes_raises(self, mock_open_zarr):
        """File sizes cannot be listed over HTTP, so asking for them fails early."""
        with self.assertRaisesRegex(ValueError, "Cannot compute file sizes"):
            open_dataset("https://example.org/cube.zarr")
        mock_open_zarr.assert_not_called()

    @patch("deep_code.utils.helper.xr.open_zarr", side_effect=OSError("404"))
    def test_https_url_open_failure_raises(self, _mock_open_zarr):
        with self.assertRaisesRegex(ValueError, "Failed to open dataset from URL"):
            open_dataset("https://example.org/cube.zarr", calc_filesizes=False)


class TestSerialize(unittest.TestCase):
    def test_set_converted_to_list(self):
        result = serialize({1, 2, 3})
        self.assertIsInstance(result, list)
        self.assertCountEqual(result, [1, 2, 3])

    def test_object_with_dict_returns_dict(self):
        class Obj:
            def __init__(self):
                self.x = 1
                self.y = 2

        result = serialize(Obj())
        self.assertEqual(result, {"x": 1, "y": 2})

    def test_unserializable_raises_type_error(self):
        with self.assertRaises(TypeError):
            serialize(42)


class TestGetOscStatus(unittest.TestCase):
    def test_osc_status(self):
        self.assertEqual(get_osc_status({"osc_status": "ongoing"}), "ongoing")

    def test_default(self):
        self.assertEqual(get_osc_status({}), "completed")

    def test_deprecated_dataset_status(self):
        with self.assertLogs("deep_code.utils.helper", level="WARNING") as logs:
            self.assertEqual(get_osc_status({"dataset_status": "planned"}), "planned")
        self.assertIn("dataset_status", logs.output[0])

    def test_osc_status_wins_over_dataset_status(self):
        config = {"osc_status": "ongoing", "dataset_status": "planned"}
        self.assertEqual(get_osc_status(config), "ongoing")
