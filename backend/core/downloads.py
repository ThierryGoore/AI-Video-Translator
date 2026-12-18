from django.http import FileResponse, HttpResponseRedirect


def file_response(field_file, filename, content_type=None):
    """Stream local files; redirect to a short-lived signed URL for remote storages (S3)."""
    try:
        path = field_file.path
    except NotImplementedError:
        return HttpResponseRedirect(field_file.url)
    return FileResponse(open(path, "rb"), as_attachment=True, filename=filename, content_type=content_type)
