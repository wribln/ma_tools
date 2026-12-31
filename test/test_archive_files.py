"""
test functions in archive_files
"""

import os
import tempfile
import unittest
import zipfile

import lib


def _touch(s_path: str, s_content: str = 'x') -> None:
    with open(s_path, 'w', encoding='utf-8') as o_file:
        o_file.write(s_content)


class TestArchiveFiles(unittest.TestCase):
    """
    test class
    """

    def setUp(self):
        self._o_temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._o_temp.cleanup)
        s_root = self._o_temp.name
        self.s_work = os.path.join(s_root, 'work')
        self.s_dest1 = os.path.join(s_root, 'remote')
        self.s_dest2 = os.path.join(s_root, 'local')
        for s_dir in (self.s_work, self.s_dest1, self.s_dest2):
            os.mkdir(s_dir)
        self.ls_dest = [self.s_dest1, self.s_dest2]

    def test_find_files(self):
        """
        only regular files with a dot after the prefix are found
        """
        _touch(os.path.join(self.s_work, 'CSD a.pdf'))
        _touch(os.path.join(self.s_work, 'CSD_b.txt'))
        _touch(os.path.join(self.s_work, 'CSD'))
        _touch(os.path.join(self.s_work, 'other.pdf'))
        os.mkdir(os.path.join(self.s_work, 'CSD.dir'))

        ls_found = lib.ls_find_files(os.path.join(self.s_work, 'CSD'))
        self.assertEqual(
            [os.path.basename(s_file) for s_file in ls_found],
            ['CSD a.pdf', 'CSD_b.txt'])

        self.assertEqual(
            lib.ls_find_files(os.path.join(self.s_work, 'nothing')), [])
        self.assertRaises(
            lib.ArchiveError, lib.ls_find_files,
            os.path.join(self.s_work, 'no_dir', 'CSD'))

    def test_plan(self):
        """
        single file: new name + extension, several: zip
        """
        s_name, ltp_members = lib.tp_plan(
            [os.path.join(self.s_work, 'CSD Titel.pdf')], 'NEW')
        self.assertEqual(s_name, 'NEW.pdf')
        self.assertEqual(ltp_members[0][1], 'NEW.pdf')

        # the part following the prefix is kept

        s_name, ltp_members = lib.tp_plan(
            [os.path.join(self.s_work, s_file) for s_file in (
                'foto-1.jpg', 'foto-2.jpg', 'foto-x.jpg',
                'foto.pdf', 'fotolast.jpg')], 'NEW')
        self.assertEqual(s_name, 'NEW.zip')
        self.assertEqual(
            [s_member for _, s_member in ltp_members],
            ['NEW-1.jpg', 'NEW-2.jpg', 'NEW-x.jpg',
             'NEW.pdf', 'NEWlast.jpg'])

        # the common start is found, whatever prefix was used to find files

        for ls_names, ls_expected in (
                (['foto-1.jpg', 'foto-2.jpg'], ['NEW-1.jpg', 'NEW-2.jpg']),
                (['Titel.pdf', 'Titel.docx'], ['NEW.pdf', 'NEW.docx']),
                (['foto.jpg', 'foto.jpeg'], ['NEW.jpg', 'NEW.jpeg']),
                (['A B-1.jpg', 'A B.pdf', 'A B.w'],
                 ['NEW-1.jpg', 'NEW.pdf', 'NEW.w'])):
            _, ltp_members = lib.tp_plan(
                [os.path.join(self.s_work, s_file) for s_file in ls_names],
                'NEW')
            self.assertEqual(
                [s_member for _, s_member in ltp_members], ls_expected)

    def test_archive_single(self):
        """
        single file is copied to both destinations and removed
        """
        s_file = os.path.join(self.s_work, 'CSD a b!.pdf')
        _touch(s_file, 'content')

        s_name = lib.s_archive([s_file], 'NEW', self.ls_dest)

        self.assertEqual(s_name, 'NEW.pdf')
        self.assertFalse(os.path.exists(s_file))
        for s_dest in self.ls_dest:
            with open(os.path.join(s_dest, 'NEW.pdf'), encoding='utf-8') \
                    as o_file:
                self.assertEqual(o_file.read(), 'content')

    def test_archive_several(self):
        """
        several files are zipped; the zip is only in the destinations
        """
        s_prefix = os.path.join(self.s_work, 'CSD')
        ls_files = [s_prefix + '_1.txt', s_prefix + '_2 x.pdf']
        _touch(ls_files[0], 'one')
        _touch(ls_files[1], 'two')
        _touch(os.path.join(self.s_work, 'unrelated.txt'))

        s_name = lib.s_archive(ls_files, 'NEW', self.ls_dest)

        self.assertEqual(s_name, 'NEW.zip')
        self.assertEqual(os.listdir(self.s_work), ['unrelated.txt'])
        for s_dest in self.ls_dest:
            with zipfile.ZipFile(os.path.join(s_dest, 'NEW.zip')) as o_zip:
                self.assertEqual(
                    sorted(o_zip.namelist()), ['NEW_1.txt', 'NEW_2 x.pdf'])
                self.assertEqual(o_zip.read('NEW_1.txt'), b'one')

    def test_archive_failures_keep_files(self):
        """
        originals stay when archiving fails or a different file exists
        """
        s_prefix = os.path.join(self.s_work, 'CSD')
        s_file = s_prefix + '.pdf'
        _touch(s_file, 'content')

        # missing destination directory

        self.assertRaises(
            lib.ArchiveError, lib.s_archive,
            [s_file], 'NEW',
            [self.s_dest1, os.path.join(self.s_work, 'missing')])
        self.assertTrue(os.path.exists(s_file))
        self.assertEqual(os.listdir(self.s_dest1), [])

        # different file with same name in second destination

        _touch(os.path.join(self.s_dest2, 'NEW.pdf'), 'other')
        self.assertRaises(
            lib.ArchiveError, lib.s_archive,
            [s_file], 'NEW', self.ls_dest)
        self.assertTrue(os.path.exists(s_file))
        self.assertEqual(os.listdir(self.s_dest1), [])

    def test_archive_source_is_a_destination(self):
        """
        a source which is also one of the requested copies is kept
        """
        s_file = os.path.join(self.s_dest1, 'NEW.pdf')
        _touch(s_file, 'content')
        self.assertEqual(
            lib.s_archive([s_file], 'NEW', self.ls_dest), 'NEW.pdf')
        for s_dest in self.ls_dest:
            self.assertTrue(os.path.isfile(os.path.join(s_dest, 'NEW.pdf')))

    def test_archive_repeat_after_partial_run(self):
        """
        an identical file in a destination is accepted
        """
        s_prefix = os.path.join(self.s_work, 'CSD')
        s_file = s_prefix + '.pdf'
        _touch(s_file, 'content')
        _touch(os.path.join(self.s_dest1, 'NEW.pdf'), 'content')

        self.assertEqual(
            lib.s_archive([s_file], 'NEW', self.ls_dest),
            'NEW.pdf')
        self.assertFalse(os.path.exists(s_file))
        self.assertTrue(os.path.exists(os.path.join(self.s_dest2, 'NEW.pdf')))


if __name__ == '__main__':
    unittest.main()
