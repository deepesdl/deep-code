import logging
import os

import xarray as xr
from xcube.core.store import new_data_store


def serialize(obj):
    """Convert non-serializable objects to JSON-compatible formats.
    Args:
        obj: The object to serialize.
    Returns:
        A JSON-compatible representation of the object.
    Raises:
        TypeError: If the object cannot be serialized.
    """
    if isinstance(obj, set):
        return list(obj)
    if hasattr(obj, "__dict__"):
        return obj.__dict__
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def get_osc_status(config: dict, logger: logging.Logger | None = None) -> str:
    """Return ``osc_status`` from a dataset config, defaulting to ``"completed"``.

    Falls back to the deprecated ``dataset_status`` key with a warning.
    """
    osc_status = config.get("osc_status")
    if not osc_status and config.get("dataset_status"):
        osc_status = config["dataset_status"]
        (logger or logging.getLogger(__name__)).warning(
            "'dataset_status' is deprecated; rename it to 'osc_status' "
            "in the dataset config."
        )
    return osc_status or "completed"


def _open_zarr_url(
    url: str, logger: logging.Logger, calc_filesizes: bool
) -> xr.Dataset:
    """Open a consolidated Zarr store over HTTP(S).

    The total store size cannot be computed over HTTP (no directory listing),
    so ``calc_filesizes`` is not supported for URLs.
    """
    if calc_filesizes:
        raise ValueError(
            f"Cannot compute file sizes for the Zarr store at {url!r} over HTTP. "
            "Use the store's S3 path as dataset_id instead."
        )
    logger.info(f"Attempting to open dataset from URL '{url}'")
    try:
        dataset = xr.open_zarr(url.rstrip("/"), consolidated=True)
    except Exception as e:
        raise ValueError(f"Failed to open dataset from URL {url!r}: {e}") from e
    logger.info(f"Successfully opened dataset from URL '{url}'")
    return dataset


def open_dataset(
    dataset_id: str,
    root: str = "deep-esdl-public",
    storage_configs: list[dict] | None = None,
    logger: logging.Logger | None = None,
    calc_filesizes: bool = True,
) -> xr.Dataset:
    """Open an xarray dataset from a specified store.

    Args:
        dataset_id: ID of the dataset (e.g., path to Zarr or NetCDF file), or the
            ``https://`` URL of a consolidated Zarr store (e.g. one served by PRR).
        storage_type: Type of storage (e.g., 's3', 'file'). Defaults to 's3'.
        root: Root path or bucket for the store. Defaults to 'deep-esdl-public'.
        storage_configs: List of storage configurations. If None, uses default S3 configs.
        logger: Optional logger for logging messages. If None, uses default logger.
        calc_filesizes: Boolean for size calculation of the Zarr store and the Zarr
            metadata. Defaults to True.

    Returns:
        xarray.Dataset: The opened dataset.

    Raises:
        ValueError: If the dataset cannot be opened with any configuration.
    """
    if logger is None:
        logger = logging.getLogger(__name__)

    if dataset_id.startswith(("https://", "http://")):
        return _open_zarr_url(dataset_id, logger, calc_filesizes)

    # Default S3 configurations
    default_configs = [
        {
            "description": "Team Storage DeepESDL v2",
            "params": {
                "storage_type": "file",
                "root": "bucket",
            },
        },
        {
            "description": "Team Storage DeepESDL v1",
            "params": {
                "storage_type": "s3",
                "root": os.environ.get("S3_USER_STORAGE_BUCKET", root),
                "storage_options": {
                    "anon": False,
                    **(
                        {
                            "key": os.environ["S3_USER_STORAGE_KEY"],
                            "secret": os.environ["S3_USER_STORAGE_SECRET"],
                        }
                        if os.environ.get("S3_USER_STORAGE_KEY")
                        and os.environ.get("S3_USER_STORAGE_SECRET")
                        else {}
                    ),
                },
            },
        },
        {
            "description": "Public store",
            "params": {
                "storage_type": "s3",
                "root": root,
                "storage_options": {"anon": True},
            },
        },
    ]

    # Use provided configs or default
    configs = storage_configs or default_configs

    # Iterate through configurations and attempt to open the dataset
    last_exception = None
    tried_configurations = []
    for config in configs:
        tried_configurations.append(config["description"])
        try:
            logger.info(
                f"Attempting to open dataset '{dataset_id}' with configuration: "
                f"{config['description']}"
            )
            store = new_data_store(
                config["params"]["storage_type"],
                root=config["params"]["root"],
                storage_options=config["params"].get("storage_options", {}),
            )
            dataset = store.open_data(dataset_id)
            if calc_filesizes:
                files = store.fs.find(f"{store.root}/{dataset_id}")
                dataset.attrs["size"] = sum(
                    store.fs.info(file)["size"] for file in files
                )
                metadata_path = f"{store.root}/{dataset_id}/.zmetadata"
                dataset.attrs["metadata_size"] = store.fs.info(metadata_path)["size"]
            logger.info(
                f"Successfully opened dataset '{dataset_id}' with configuration: "
                f"{config['description']}"
            )
            return dataset
        except Exception as e:
            logger.error(
                f"Failed to open dataset '{dataset_id}' with configuration: "
                f"{config['description']}. Error: {e}"
            )
            last_exception = e

    raise ValueError(
        f"Failed to open dataset with ID '{dataset_id}'. "
        f"Tried configurations: {', '.join(tried_configurations)}. "
        f"Last error: {last_exception}"
    )
