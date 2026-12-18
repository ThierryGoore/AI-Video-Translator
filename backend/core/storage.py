"""Helpers so pipeline stages work on local paths whatever the storage backend."""
import contextlib
import os
import shutil
import tempfile

from django.core.files import File


@contextlib.contextmanager
def local_path(field_file):
    """Yield a local filesystem path for a FieldFile (downloads it if remote)."""
    try:
        yield field_file.path
        return
    except NotImplementedError:
        pass
    suffix = os.path.splitext(field_file.name)[1]
    fd, tmp = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    try:
        with field_file.open("rb") as src, open(tmp, "wb") as dst:
            shutil.copyfileobj(src, dst)
        yield tmp
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.remove(tmp)


def save_local_file(field_file_attr, instance, path, name):
    """Copy a local file into the FileField `field_file_attr` of `instance`."""
    with open(path, "rb") as fh:
        getattr(instance, field_file_attr).save(name, File(fh), save=False)
