"""
test clipboard handling of main_row
"""

import unittest
from unittest.mock import patch

from lib import main_row


class TestRow(unittest.TestCase):
    """
    test class
    """

    @patch('builtins.print')
    @patch('pyperclip.paste', return_value='')
    def test_empty_clipboard_fails(self, _mock_paste, mock_print):
        """
        an empty clipboard (e.g. after a completed run) is refused
        """
        with self.assertRaises(SystemExit) as o_context:
            main_row.main()
        self.assertEqual(o_context.exception.code, 1)
        mock_print.assert_called_with(
            '>>> clipboard is empty: copy a record from the spreadsheet')


if __name__ == '__main__':
    unittest.main()
