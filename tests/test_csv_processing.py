#!/usr/bin/env python3
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from main import load_dataset

def test_csv_processes_all_rows():
    test_csv = os.path.join(os.path.dirname(__file__), 'test_data.csv')
    with open(test_csv, 'w') as f:
        f.write('task_type,task_text\n')
        for i in range(10):
            f.write('bug_fix,Task ' + str(i) + '\n')
    tasks = load_dataset(test_csv)
    assert len(tasks) == 10
    os.remove(test_csv)
    print('CSV processing test passed: 10 rows processed correctly')

if __name__ == '__main__':
    test_csv_processes_all_rows()