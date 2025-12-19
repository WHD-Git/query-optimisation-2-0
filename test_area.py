import query_processor
from query_processor import run_processor
import folder_operations
import os

import os

path = "C:\\Users\\JonathanWoolhouse\\OneDrive - Woolhouse Digital\\Work & Career Files\\Python Dev"
query_dir = os.path.join(path,'query')

dir = query_dir

os.chdir(dir)

test_file = os.path.join(query_dir,"query_sheet_input.csv")

processor = query_processor.QueryProcessor(
    num_queries_or_range="10",
    k_value="5",
    project_directory="C:\\Users\\JonathanWoolhouse\\PycharmProjects\\submodular-optimization",
    prompt_file="prompt-v1.txt",
    output_dir = query_dir
)

result = processor.process_csv(test_file)

print(f"CSV exported to: {result.get('csv_exported')}")
