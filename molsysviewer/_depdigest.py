# molsysviewer/_depdigest.py

from ._private.exceptions import LibraryNotFoundError

LIBRARIES = {
    "blender": {"type": "soft", "kind": "executable", "executable": "blender", "pypi": None, "conda": None},
    "rsvg-convert": {
        "type": "soft",
        "kind": "executable",
        "executable": "rsvg-convert",
        "pypi": None,
        "conda": "librsvg",
        "channel": "conda-forge",
    },
    "PIL": {"type": "soft", "pypi": "Pillow", "conda": "pillow", "channel": "conda-forge"},
    "imageio": {"type": "soft", "pypi": "imageio"},
    "matplotlib": {"type": "soft", "pypi": "matplotlib", "conda": "matplotlib", "channel": "conda-forge"},
    "imageio_ffmpeg": {"type": "soft", "pypi": "imageio-ffmpeg", "conda": "imageio-ffmpeg", "channel": "conda-forge"},
    "numpy": {"type": "hard", "pypi": "numpy"},
    "molsysmt": {"type": "hard", "pypi": None, "conda": "molsysmt", "channel": "uibcdf"},
    "anywidget": {"type": "hard", "pypi": "anywidget"},
    "pyunitwizard": {"type": "hard", "pypi": None, "conda": "pyunitwizard", "channel": "uibcdf"},
    "smonitor": {"type": "hard", "pypi": None, "conda": "smonitor", "channel": "uibcdf"},
    "depdigest": {"type": "hard", "pypi": None, "conda": "depdigest", "channel": "uibcdf"},
    "argdigest": {"type": "hard", "pypi": None, "conda": "argdigest", "channel": "uibcdf"},
}

MAPPING = {
    "molsysmt_MolSys": "molsysmt",
    "file_h5msm": "molsysmt",
    "file_pdb": "molsysmt",
}

SHOW_ALL_CAPABILITIES = True

EXCEPTION_CLASS = LibraryNotFoundError
DOC_URL = "https://www.uibcdf.org/molsysviewer"
