import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path
from pipeline.run import build,validate

class PipelineTests(unittest.TestCase):
    def test_duplicate_key_rejected(self):
        data={
          'production':([{'module_id':'m','line_id':'E4','production_date':'2026-01-01','packing_completed':'1'}]*2,[]),
          'quality':([],[]),'capacity':([],[]),'lines':([{'line_id':'E4'}],[])
        }
        with self.assertRaisesRegex(ValueError,'duplicate primary key'): validate(data)

    def test_missing_column_rejected(self):
        from pipeline.run import read_csv
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp,'test.csv').write_text('a,b\n1,2\n')
            with self.assertRaisesRegex(ValueError,'missing columns'):
                read_csv(Path(tmp),'test.csv',('module_id',))

if __name__=='__main__': unittest.main()
