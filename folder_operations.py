import os


def find_csv(directory):
    os.chdir(directory)
    titles = []
    # Walk through all files and subdirectories
    for dirpath, dirnames, files in os.walk(directory):
        for file in files:
            if file.endswith('.csv'):
                file_path = os.path.join(dirpath, file)
                try:
                    titles.append(file)
                except Exception as e:
                    print(f"Failed to read {file_path}: {e}")

    # Print the list of titles with indices
    for i, title in enumerate(titles):
        print(f'{i}. {title}')
    return titles
    # Get user input as an integer

def file_action(directory):
    doc_list = find_csv(directory)
    query_sheet = int(input("Which CSV would you like to run queries from?"))
    query_loader.main(query_sheet)
