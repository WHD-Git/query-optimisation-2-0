import pandas as pd
import json
import ast
import os
from urllib.parse import urlparse



import pandas as pd
import json
from urllib.parse import urlparse


def parse_bright_data_csv(file_path):
    """
    Parse the hamper CSV file and restructure it according to the specified format.
    Captures ALL URLs from both links_attached and citations columns.

    Args:
        file_path (str): Path to the CSV file

    Returns:
        pd.DataFrame: Restructured dataframe with format "prompt,answer_text,url,domain,position,cited,in_links_attached"
    """

    # Read the CSV file
    df = pd.read_csv(file_path)

    # Initialize list to store processed rows
    processed_rows = []

    for index, row in df.iterrows():
        prompt = row['prompt']
        answer_text = row['answer_text']
        links_attached = row['links_attached']
        citations = row['citations']

        # Parse links_attached to get URLs with positions
        links_data = {}  # url -> position
        if not (pd.isna(links_attached) or links_attached == '' or links_attached == '[]'):
            try:
                links_list = json.loads(links_attached)
                for link_info in links_list:
                    url = link_info.get('url', '')
                    position = link_info.get('position', None)
                    if url:
                        links_data[url] = position
            except (json.JSONDecodeError, TypeError, KeyError) as e:
                print(f"Error parsing links_attached for row {index}: {e}")

        # Parse citations to get all URLs with their citation status
        citations_data = {}  # url -> cited_status
        all_citation_urls = set()
        if not (pd.isna(citations) or citations == '' or citations == '[]'):
            try:
                citations_list = json.loads(citations)
                for citation in citations_list:
                    url = citation.get('url', '')
                    cited_status = citation.get('cited', False)
                    if url:
                        citations_data[url] = cited_status
                        all_citation_urls.add(url)
            except (json.JSONDecodeError, TypeError, KeyError) as e:
                print(f"Error parsing citations for row {index}: {e}")

        # Get all unique URLs from both sources
        all_urls = set(links_data.keys()) | all_citation_urls

        # If no URLs found in either column, create a row with None values
        if not all_urls:
            processed_rows.append({
                'prompt': prompt,
                'answer_text': answer_text,
                'url': None,
                'domain': None,
                'position': None,
                'cited': None,
                'in_links_attached': None
            })
            continue

        # Process each unique URL
        for url in all_urls:
            # Extract domain from URL
            domain = None
            if url:
                try:
                    parsed_url = urlparse(url)
                    domain = parsed_url.netloc
                    # Remove 'www.' prefix if present
                    if domain.startswith('www.'):
                        domain = domain[4:]
                except:
                    domain = None

            # Get position (only available if URL is in links_attached)
            position = links_data.get(url, None)

            # Get citation status (from citations column)
            cited = citations_data.get(url, False)

            # Check if URL is in links_attached
            in_links_attached = url in links_data

            processed_rows.append({
                'prompt': prompt,
                'answer_text': answer_text,
                'url': url,
                'domain': domain,
                'position': position,
                'cited': cited,
                'in_links_attached': in_links_attached
            })

    # Create final dataframe
    result_df = pd.DataFrame(processed_rows)

    return result_df


def parse_hamper_csv_from_dataframe(df):
    """
    Parse an already loaded dataframe with the same restructuring logic.
    Captures ALL URLs from both links_attached and citations columns.

    Args:
        df (pd.DataFrame): Input dataframe

    Returns:
        pd.DataFrame: Restructured dataframe with format "prompt,answer_text,url,domain,position,cited,in_links_attached"
    """
    # Initialize list to store processed rows
    processed_rows = []

    for index, row in df.iterrows():
        prompt = row['prompt']
        answer_text = row['answer_text']
        links_attached = row['links_attached']
        citations = row['citations']

        # Parse links_attached to get URLs with positions
        links_data = {}  # url -> position
        if not (pd.isna(links_attached) or links_attached == '' or links_attached == '[]'):
            try:
                links_list = json.loads(links_attached)
                for link_info in links_list:
                    url = link_info.get('url', '')
                    position = link_info.get('position', None)
                    if url:
                        links_data[url] = position
            except (json.JSONDecodeError, TypeError, KeyError) as e:
                print(f"Error parsing links_attached for row {index}: {e}")

        # Parse citations to get all URLs with their citation status
        citations_data = {}  # url -> cited_status
        all_citation_urls = set()
        if not (pd.isna(citations) or citations == '' or citations == '[]'):
            try:
                citations_list = json.loads(citations)
                for citation in citations_list:
                    url = citation.get('url', '')
                    cited_status = citation.get('cited', False)
                    if url:
                        citations_data[url] = cited_status
                        all_citation_urls.add(url)
            except (json.JSONDecodeError, TypeError, KeyError) as e:
                print(f"Error parsing citations for row {index}: {e}")

        # Get all unique URLs from both sources
        all_urls = set(links_data.keys()) | all_citation_urls

        # If no URLs found in either column, create a row with None values
        if not all_urls:
            processed_rows.append({
                'prompt': prompt,
                'answer_text': answer_text,
                'url': None,
                'domain': None,
                'position': None,
                'cited': None,
                'in_links_attached': None
            })
            continue

        # Process each unique URL
        for url in all_urls:
            # Extract domain from URL
            domain = None
            if url:
                try:
                    from urllib.parse import urlparse
                    parsed_url = urlparse(url)
                    domain = parsed_url.netloc
                    # Remove 'www.' prefix if present
                    if domain.startswith('www.'):
                        domain = domain[4:]
                except:
                    domain = None

            # Get position (only available if URL is in links_attached)
            position = links_data.get(url, None)

            # Get citation status (from citations column)
            cited = citations_data.get(url, False)

            # Check if URL is in links_attached
            in_links_attached = url in links_data

            processed_rows.append({
                'prompt': prompt,
                'answer_text': answer_text,
                'url': url,
                'domain': domain,
                'position': position,
                'cited': cited,
                'in_links_attached': in_links_attached
            })

    # Create final dataframe
    result_df = pd.DataFrame(processed_rows)

    return result_df

path = "C:\\Users\\JonathanWoolhouse\\OneDrive - Woolhouse Digital\\Work & Career Files\\Python Dev"
query_dir = os.path.join(path,'query')

dir = query_dir

os.chdir(dir)

test_file = os.path.join(query_dir,"bd_20250909_121638_0.csv")

df = parse_bright_data_csv(test_file)

csv_path = os.path.join(query_dir,"bright_data_output.csv")
df.to_csv(csv_path, index=False, encoding='utf-8')