import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from pypdf import PdfReader

from . import SOURCE, export_pdf
from .figures import CHARTS


class ExportTests(unittest.TestCase):
    def test_illustrated_book(self):
        text = SOURCE.read_text(encoding='utf-8-sig')
        keys = re.findall(r'^> \*\*Figure .*?`(fig-[\w-]+)`', text, re.MULTILINE)
        self.assertCountEqual(keys, CHARTS.keys())
        with TemporaryDirectory() as folder:
            output = export_pdf(output=Path(folder) / 'book.pdf')
            reader = PdfReader(output)
            pages = [page.extract_text() for page in reader.pages]
            book = ' '.join(' '.join(pages).split())
            self.assertNotIn('placeholder:', book)
            self.assertNotIn('Description:', book)
            for number in range(1, 9):
                self.assertIn(f'Chapter {number}:', book)
            for number in range(1, len(keys) + 1):
                label = f'Figure {number}.'
                matches = [index for index, page in enumerate(pages) if label in page]
                self.assertEqual(len(matches), 1, label)
                self.assertGreater(len(reader.pages[matches[0]].images), 0, label)
            self.assertGreaterEqual(sum(len(page.images) for page in reader.pages),
                                    len(keys) + len(re.findall(r'^\$\$', text, re.MULTILINE)))

    def test_original_pdf_is_protected(self):
        with TemporaryDirectory() as folder:
            source = Path(folder) / 'rules.md'
            with self.assertRaises(ValueError):
                export_pdf(source, source.with_suffix('.pdf'))