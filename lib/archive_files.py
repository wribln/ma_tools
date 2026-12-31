"""archive_files

Helper functions to archive the files belonging to a new reference:
the files are found by their common name prefix, renamed to the new
archive name, zipped if there is more than one, copied to all archive
directories and removed from the work area.

Nothing is renamed or removed before all copies have been made, so
a failure leaves the original files untouched.
"""
import filecmp
import os
import shutil
import tempfile
import zipfile


class ArchiveError(Exception):
    """
    raised when files cannot be archived; the message is meant
    to be shown to the user
    """


def ls_find_files(s_path_prefix: str) -> list:
    """
    Return the sorted list of regular files whose path starts with
    s_path_prefix and which have a dot somewhere after the prefix
    (i.e. the equivalent of the shell pattern <prefix>*.*)
    """
    assert s_path_prefix, 's_path_prefix must not be empty'

    s_dir = os.path.dirname(s_path_prefix) or '.'
    s_base = os.path.basename(s_path_prefix)

    ls_result = []
    try:
        with os.scandir(s_dir) as o_entries:
            for o_entry in o_entries:
                if (o_entry.name.startswith(s_base)
                        and '.' in o_entry.name[len(s_base):]
                        and o_entry.is_file()):
                    ls_result.append(os.path.join(s_dir, o_entry.name))
    except OSError as o_this_error:
        raise ArchiveError(
            "Cannot read directory >{0}<: {1}".format(s_dir, o_this_error)
            ) from o_this_error
    return sorted(ls_result)


def s_common_stem(ls_files: list) -> str:
    """
    Return the part all file names have in common at their start,
    not counting extensions and trailing separators, e.g.:

    foto.pdf, foto-1.jpg, fotolast.jpg  ->  'foto'
    foto-1.jpg, foto-2.jpg              ->  'foto'
    """
    assert ls_files, 'ls_files must not be empty'

    ls_names = [os.path.splitext(os.path.basename(s_file))[0]
                for s_file in ls_files]
    return os.path.commonprefix(ls_names).rstrip('-_ .')


def tp_plan(ls_files: list, s_new_name: str) -> tuple:
    """
    Plan the archive: returns a tuple (archive file name, list of
    tuples (source file, name inside archive)).

    A single file is archived under s_new_name plus its extension.
    Several files are zipped into s_new_name.zip; inside the zip the
    common start of the file names (see s_common_stem) is replaced by
    s_new_name and the rest of each name is kept, e.g.:
    foto.pdf -> NEW.pdf, foto-1.jpg -> NEW-1.jpg, fotolast.jpg
    -> NEWlast.jpg.
    """
    assert ls_files, 'ls_files must not be empty'
    assert s_new_name, 's_new_name must not be empty'

    if len(ls_files) == 1:
        s_ext = os.path.splitext(ls_files[0])[1]
        return (s_new_name + s_ext, [(ls_files[0], s_new_name + s_ext)])

    n_stem = len(s_common_stem(ls_files))
    ltp_members = [
        (s_file, s_new_name + os.path.basename(s_file)[n_stem:])
        for s_file in ls_files]
    return (s_new_name + '.zip', ltp_members)


def s_archive(
        ls_files: list,
        s_new_name: str,
        ls_dest_dirs: list) -> str:
    """
    Archive the files: copy them (zipped, if more than one) under the
    new name into every directory in ls_dest_dirs, then remove the
    original files. Returns the name of the archived file.

    An original which is itself one of the requested copies is kept.

    An existing identical file in a destination is accepted (so a run
    can be repeated after a partial failure); an existing file with
    different contents is an error and nothing is changed.
    """
    s_archive_name, ltp_members = tp_plan(ls_files, s_new_name)

    for s_dest in ls_dest_dirs:
        if not os.path.isdir(s_dest):
            raise ArchiveError(
                "Archive directory does not exist: >{0}<".format(s_dest))

    with tempfile.TemporaryDirectory() as s_temp_dir:
        s_source = os.path.join(s_temp_dir, s_archive_name)

        # prepare the file to be archived

        if len(ltp_members) == 1:
            shutil.copy2(ltp_members[0][0], s_source)
        else:
            try:
                with zipfile.ZipFile(
                        s_source, 'w', zipfile.ZIP_DEFLATED) as o_zip:
                    for s_file, s_member in ltp_members:
                        o_zip.write(s_file, s_member)
            except OSError as o_this_error:
                raise ArchiveError(
                    "Cannot create zip file: {0}".format(o_this_error)
                    ) from o_this_error

        # check all destinations before copying anywhere

        ls_to_copy = []
        for s_dest in ls_dest_dirs:
            s_target = os.path.join(s_dest, s_archive_name)
            if os.path.exists(s_target):
                if not filecmp.cmp(s_source, s_target, shallow=False):
                    raise ArchiveError(
                        "File already exists with different contents: "
                        ">{0}<".format(s_target))
            else:
                ls_to_copy.append(s_target)

        # copy

        for s_target in ls_to_copy:
            try:
                shutil.copy2(s_source, s_target)
            except OSError as o_this_error:
                if os.path.exists(s_target):
                    os.remove(s_target)
                raise ArchiveError(
                    "Cannot copy to >{0}<: {1}".format(s_target, o_this_error)
                    ) from o_this_error

    # everything is archived: remove the originals, but never one of
    # the copies just requested

    ls_targets = [os.path.join(s_dest, s_archive_name)
                  for s_dest in ls_dest_dirs]
    for s_file, _ in ltp_members:
        if not any(os.path.samefile(s_file, s_target)
                   for s_target in ls_targets):
            os.remove(s_file)

    return s_archive_name
