"""ma_row

Process a single row: Perform checks, create backup filename and prepare
a HTML snippet for a single reference from the clipboard. This is for
situations when a new reference should be processed quickly for simple
insertion into an existing list2.htm listing or unto the website (the
format is to suit radelnohnealter.de/presse)

If a file prefix is given, the whole processing of a new reference is
guided step by step: the files starting with the prefix are archived
under the new filename (see lib/archive_files.py), then the archive
filename and the HTML snippet are put on the clipboard one after the
other, ready to be pasted into the spreadsheet and the web page.
"""
import os
import sys
import locale
import re
import pyperclip

from lib import ConfigParams as CP
from lib import ErrorReports as ER
from lib import ArchiveError
from lib import ls_find_files
from lib import tp_plan
from lib import s_archive

from lib import s_format_heading
from lib import s_format_entry
from lib import s_make_backup_filename
from lib import s_check_date
from lib import TagString
from lib import s_icons

# the following are indeces into the row being processed:

_COL_MEDIA = 1
_COL_DATE = 2
_COL_PLACE = 3
_COL_REGION = 4
_COL_TITLE = 6
_COL_SUBTITLE = 7
_COL_URL = 9
_COL_COMMENT = 12
_COL_COUNT = 13  # total number of columns needed to process request


def s_format_backup_filename(
        s_date: str, s_title: str, s_subtitle: str) -> str:
    """
    create filename for backup file using date, title and
    - optionally - subtitle
    """

    s_date_new = (s_date.replace('-', '') + '00000000')[:8]
    return s_make_backup_filename(s_date_new, s_title, s_subtitle)


def s_resolve_prefix(s_prefix: str, s_work_dir: str) -> str:
    """
    Return the full path prefix: a prefix which is not an absolute path
    (after expanding ~) is taken relative to the work directory.
    """
    s_path = os.path.expanduser(s_prefix)
    if os.path.isabs(s_path):
        return s_path
    return os.path.join(os.path.expanduser(s_work_dir), s_path)


def i_archive_and_copy(
        s_config_filename: str,
        s_prefix: str,
        s_filename: str,
        s_snippet: str) -> int:
    """
    Guided processing after the record has been checked: archive the
    files starting with s_prefix under s_filename, then offer the
    archive filename and the HTML snippet for pasting.
    Returns the exit code.
    """
    o_params = CP(ER(), s_config_filename)
    s_path_prefix = s_resolve_prefix(
        s_prefix, o_params.s_get_config_path('work_dir'))
    ls_dest_dirs = [
        os.path.expanduser(o_params.s_get_config_path('remote_files')),
        os.path.expanduser(o_params.s_get_config_path('ref_files'))]

    # find files and ask for confirmation

    try:
        ls_files = ls_find_files(s_path_prefix)
        if not ls_files:
            print(">>> No files found: {0}*.*".format(s_path_prefix))
            return 2

        s_archive_name, ltp_members = tp_plan(
            ls_files, s_path_prefix, s_filename)
    except ArchiveError as o_this_error:
        print(">>> {0}".format(o_this_error))
        return 3

    print("Files to be archived as {0}:".format(s_archive_name))
    for s_file, s_member in ltp_members:
        # the new name is already shown above: abbreviate it here
        if s_member.startswith(s_filename):
            s_member = '<new name>' + s_member[len(s_filename):]
        print("  {0}\n    -> {1}".format(s_file, s_member))
    print("Destinations:")
    for s_dest in ls_dest_dirs:
        print("  {0}".format(s_dest))
    if input("Archive now? [y|N] ").strip().lower() != 'y':
        print("Nothing archived.")
        return 4

    # archive

    try:
        s_archive_name = s_archive(
            ls_files, s_path_prefix, s_filename, ls_dest_dirs)
    except ArchiveError as o_this_error:
        print(">>> Not archived: {0}".format(o_this_error))
        print("The original files have not been removed.")
        return 3
    print("Archived: {0}".format(s_archive_name))

    # paste the archive filename into the spreadsheet,
    # then the snippet into the web page

    # the content is also shown, so it can be copied from the screen
    # should the clipboard be changed before it is pasted

    pyperclip.copy(s_archive_name)
    print("\n{0}".format(s_archive_name))
    input("\nThe archive filename (above) is on the clipboard: paste it into "
          "the spreadsheet,\nthen press Enter. ")

    pyperclip.copy(s_snippet)
    print("\n{0}".format(s_snippet))
    input("\nThe HTML snippet (above) is on the clipboard: paste it into "
          "the web page,\nthen press Enter. ")

    # the record has been processed: empty the clipboard so that
    # a second call cannot process the same record again

    pyperclip.copy('')
    print("\nClipboard emptied.")
    return 0


def main(s_config_filename: str = 'ma_tools.ini', s_prefix: str = None) -> int:
    """
    process one record from the clipboard;
    if s_prefix is given, also archive the files with this prefix
    """

    locale.setlocale(locale.LC_ALL, "de_DE.utf-8")

    # expect a complete record on the clipboard,
    # or at least as many columns as needed for this functionality

    s_record = pyperclip.paste()
    l_record = list(s_record.split('\t'))

    if not s_record.strip():
        print('>>> clipboard is empty: copy a record from the spreadsheet')
        sys.exit(1)

    if len(l_record) < _COL_COUNT:
        print(
            '>>> insufficient data: clipboard contains only {0} columm(s)'
            .format(len(l_record)+1)
            )
        sys.exit(1)

    # perform basic Checks

    def b_pass_basic_checks(i_col: int, b_required=False) -> bool:
        """
        function providing basic checks to be made frequently
        """
        nonlocal l_record

        # required fields must not be empty
        # empty fields must not have white spaces

        if not l_record[i_col].strip():

            if b_required:
                print(
                    '>>> Column {0} must not be empty.'
                    .format(i_col)
                )
                return False

            if l_record[i_col]:
                print(
                    '>>> Column {0} contains only white spaces.'
                    .format(i_col)
                )
                return False

            if re.findall('\n', l_record[i_col]):
                print(
                    '>>> Column {0} contains new line characters.'
                    .format(i_col)
                )
                return False

        return True

    b_ok = b_pass_basic_checks(_COL_URL) \
        and b_pass_basic_checks(_COL_DATE, True) \
        and b_pass_basic_checks(_COL_MEDIA, True) \
        and b_pass_basic_checks(_COL_PLACE) \
        and b_pass_basic_checks(_COL_REGION, True) \
        and b_pass_basic_checks(_COL_TITLE, True) \
        and b_pass_basic_checks(_COL_SUBTITLE)

    # fix place if only region given

    if l_record[_COL_PLACE]:
        s_region = l_record[_COL_PLACE]
    else:
        s_region = l_record[_COL_REGION]

    # check date

    s_date = s_check_date(l_record[_COL_DATE])
    b_ok = (b_ok and (s_date not in ('invalid', 'too early')))

    if not b_ok:
        sys.exit(1)

    # check remarks for tags

    o_tags = TagString(l_record[_COL_COMMENT])
    o_tags.with_simple('#paywall')
    o_tags.with_simple('#keepname')
    o_tags.with_excls('#media_type', ['#video', '#audio', '#pdf'])
    i_check = o_tags.i_check_tags()
    if i_check > 0:
        print(
            '>>> Issue with tags in column {0}, code: {1}'
            .format(_COL_COMMENT, i_check)
            )
    ls_bad_tags = o_tags.l_unknown_tags()
    if ls_bad_tags: # list of bad tags is not empty
        print(
            '>>> Unknown tags in column {0}: {1}.'
            .format(_COL_COMMENT, ls_bad_tags)
            )

    sl_tags = []
    if o_tags.b_has_simple_tag('#paywall'):
        sl_tags.append('#paywall')
    sl_tags.append(o_tags.s_get_excls_tag('#media_type', '#other'))
    s_icon_list = s_icons(sl_tags)

    # done checking and preparing, ready to start output

    s_filename = s_format_backup_filename(
        s_date,
        l_record[_COL_TITLE],
        l_record[_COL_SUBTITLE]
        )
    s_snippet = s_format_heading(s_region) + '\n' + s_format_entry(
        l_record[_COL_TITLE],
        l_record[_COL_SUBTITLE],
        l_record[_COL_URL],
        l_record[_COL_MEDIA],
        l_record[_COL_DATE],
        s_icon_list)

    print("\n{0}\n".format(s_filename))
    print(s_snippet)
    print()

    if s_prefix is None:
        pyperclip.copy(s_filename)
        return 0

    return i_archive_and_copy(
        s_config_filename, s_prefix, s_filename, s_snippet)
