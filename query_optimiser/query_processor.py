# Configure logging
import logging
import os
import sys
import subprocess
import json
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv

PACKAGE_DIR = Path(__file__).resolve().parent          # .../query_optimiser
REPO_ROOT = PACKAGE_DIR.parent                         # .../submodular-optimization
PROMPTS_DIR = REPO_ROOT / "prompts"

load_dotenv(REPO_ROOT / ".env")

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class QueryProcessor:
    def __init__(self, num_queries_or_range="10", k_value="5", project_directory=None, api_key=None,
                 prompt_file="prompt-v1.txt", output_dir=None):
        """
        Initialize the QueryProcessor with default values

        Args:
            num_queries_or_range (str): Hard-coded value for num_queries_or_range parameter
            k_value (str): Hard-coded value for k parameter
            project_directory (str): Path to your JS project directory (optional)
            api_key (str): Google Generative AI API key (optional)
            prompt_file (str): Name of the prompt file to use (should exist in project directory)
            output_dir (str): Directory to save the results CSV (optional)
        """
        self.num_queries_or_range = num_queries_or_range
        self.k_value = k_value
        self.project_directory = str(Path(project_directory).resolve()) if project_directory else str(REPO_ROOT)
        self.prompt_file = prompt_file
        self.output_dir = output_dir or os.getcwd()
        self.temp_files = []  # Track temporary files for cleanup
        self.results = []  # Store results for each query

        # Set API key environment variable if provided
        if api_key:
            os.environ['GOOGLE_GENERATIVE_AI_API_KEY'] = api_key
            logger.info("API key set from parameter")
        elif 'GOOGLE_GENERATIVE_AI_API_KEY' in os.environ:
            logger.info("API key found in environment variables")
        else:
            logger.warning(
                "No Google Generative AI API key found. Set GOOGLE_GENERATIVE_AI_API_KEY environment variable or pass api_key parameter")

        # Validate project directory and prompt file
        if not os.path.exists(os.path.join(self.project_directory, 'package.json')):
            logger.warning(f"No package.json found in {self.project_directory}")
            logger.warning("Make sure you're in the correct Node.js project directory")

        # Check if prompt file exists
        prompt_file_path = os.path.join(self.project_directory, "prompts", self.prompt_file)
        if not os.path.exists(prompt_file_path):
            logger.error(f"Prompt file not found: {prompt_file_path}")
            logger.error("Make sure the prompt file exists in your project directory")

    def run_command(self, command, description=""):
        """
        Run a shell command and handle errors

        Args:
            command (list): Command to run as list of strings
            description (str): Description of the command for logging

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            logger.info(f"Running: {description}")
            logger.debug(f"Command: {' '.join(command)}")
            logger.debug(f"Working directory: {self.project_directory}")

            # On Windows, we need to use shell=True and potentially find npm.cmd
            if os.name == 'nt':  # Windows
                # Try to find npm.cmd or npm.exe
                npm_path = None
                for path in os.environ.get('PATH', '').split(os.pathsep):
                    for npm_name in ['npm.cmd', 'npm.exe', 'npm']:
                        potential_path = os.path.join(path, npm_name)
                        if os.path.exists(potential_path):
                            npm_path = potential_path
                            break
                    if npm_path:
                        break

                if command[0] == 'npm' and npm_path:
                    command[0] = npm_path

                result = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    check=True,
                    cwd=self.project_directory,
                    shell=True
                )
            else:  # Unix-like systems
                result = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    check=True,
                    cwd=self.project_directory,
                    env=os.environ.copy()
                )

            # Log both stdout and stderr for debugging
            if result.stdout:
                logger.info(f"Command output: {result.stdout}")
            if result.stderr:
                logger.warning(f"Command stderr: {result.stderr}")

            return True

        except subprocess.CalledProcessError as e:
            logger.error(f"Command failed: {description}")
            logger.error(f"Return code: {e.returncode}")
            logger.error(f"stdout: {e.stdout}")
            logger.error(f"stderr: {e.stderr}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error running {description}: {str(e)}")
            return False

    def run_submodular_with_output_capture(self, command, original_query, row_index):
        """
        Run submodular optimization and extract selected queries from console output

        Args:
            command (list): Command to run
            original_query (str): The original query
            row_index (int): Index of the row being processed

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            logger.info(f"Running submodular optimization for row {row_index + 1}")
            logger.debug(f"Command: {' '.join(command)}")
            logger.debug(f"Working directory: {self.project_directory}")

            # Run the command and capture output
            if os.name == 'nt':  # Windows
                result = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    check=True,
                    cwd=self.project_directory,
                    shell=True
                )
            else:  # Unix-like systems
                result = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    check=True,
                    cwd=self.project_directory,
                    env=os.environ.copy()
                )

            # Log the output
            if result.stdout:
                logger.info(f"Submodular optimization output: {result.stdout}")
            if result.stderr:
                logger.warning(f"Submodular optimization stderr: {result.stderr}")

            # Extract selected queries from the output
            optimized_queries = self.extract_queries_from_output(result.stdout)

            # Store the result
            self.results.append({
                'original_query': original_query,
                'row_index': row_index + 1,
                'optimized_queries': optimized_queries,
                'num_optimized': len(optimized_queries)
            })

            logger.info(f"Successfully extracted {len(optimized_queries)} optimized queries")
            return True

        except subprocess.CalledProcessError as e:
            logger.error(f"Submodular optimization failed for row {row_index + 1}")
            logger.error(f"Return code: {e.returncode}")
            logger.error(f"stdout: {e.stdout}")
            logger.error(f"stderr: {e.stderr}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error in submodular optimization for row {row_index + 1}: {str(e)}")
            return False

    def extract_queries_from_output(self, output):
        """
        Extract the selected queries from the console output

        Args:
            output (str): Console output from submodular optimization

        Returns:
            list: List of selected queries
        """
        queries = []

        try:
            lines = output.split('\n')
            in_selected_section = False

            for line in lines:
                line = line.strip()

                # Look for the "Selected queries:" section
                if "Selected queries:" in line:
                    in_selected_section = True
                    continue

                # Stop when we hit another section or empty line after selected queries
                if in_selected_section:
                    if line.startswith("Time taken:") or line.startswith("Output saved to") or line == "":
                        break

                    # Extract queries that start with numbers (1. 2. 3. etc.)
                    if line and line[0].isdigit() and '. ' in line:
                        # Find the first dot and space, then take everything after that
                        dot_index = line.find('. ')
                        if dot_index != -1:
                            query = line[dot_index + 2:].strip()
                            if query:
                                queries.append(query)

            logger.info(f"Extracted {len(queries)} queries from console output")
            logger.debug(f"Extracted queries: {queries}")

            return queries

        except Exception as e:
            logger.error(f"Error extracting queries from output: {str(e)}")
            return []

    def process_single_query(self, query, row_index):
        """
        Process a single query through the three-step pipeline

        Args:
            query (str): The query to process
            row_index (int): Index of the row being processed

        Returns:
            bool: True if all steps successful, False otherwise
        """
        logger.info(f"Processing query {row_index + 1}: {query[:50]}...")

        # Output file will be named based on the prompt file
        output_file = f"output-{self.prompt_file}.json"

        try:
            # Step 1: Run generate command with proper prompt file
            prompt_arg = self.prompt_file

            # If prompts are stored under /prompts, pass a relative path that Node can find from project_directory
            prompts_candidate = os.path.join(self.project_directory, "prompts", self.prompt_file)
            if os.path.exists(prompts_candidate):
                prompt_arg = os.path.join("prompts", self.prompt_file)

            generate_cmd = [
                "npm", "run", "generate",
                prompt_arg,
                query,
                self.num_queries_or_range
            ]

            if not self.run_command(generate_cmd, f"Generate step for row {row_index + 1}"):
                return False

            # Step 2: Run embed command
            embed_cmd = ["npm", "run", "embed", output_file]

            if not self.run_command(embed_cmd, f"Embed step for row {row_index + 1}"):
                return False

            # Step 3: Run submodular optimization and capture output
            submodular_cmd = ["node", "submodular_optimization.js", self.k_value]

            # Use the method that captures console output
            if not self.run_submodular_with_output_capture(submodular_cmd, query, row_index):
                return False

            logger.info(f"Successfully processed query {row_index + 1}")
            return True

        except Exception as e:
            logger.error(f"Error processing query {row_index + 1}: {str(e)}")
            return False

    def process_csv(self, csv_file_path, query_column="query"):
        """
        Process all queries from a CSV file

        Args:
            csv_file_path (str): Path to the CSV file
            query_column (str): Name of the column containing queries

        Returns:
            dict: Summary of processing results
        """
        try:
            # Load CSV
            logger.info(f"Loading CSV from: {csv_file_path}")
            df = pd.read_csv(csv_file_path)

            if query_column not in df.columns:
                logger.error(f"Column '{query_column}' not found in CSV. Available columns: {list(df.columns)}")
                return {"success": False, "error": f"Column '{query_column}' not found"}

            # Remove any NaN values
            df = df.dropna(subset=[query_column])
            total_queries = len(df)

            logger.info(f"Found {total_queries} queries to process")

            # Process each query
            successful = 0
            failed = 0

            for index, row in df.iterrows():
                query = str(row[query_column]).strip()

                if not query:
                    logger.warning(f"Empty query in row {index + 1}, skipping")
                    continue

                if self.process_single_query(query, index):
                    successful += 1
                else:
                    failed += 1
                    logger.warning(f"Failed to process query in row {index + 1}")

            # Export results to CSV
            csv_path = None
            if successful > 0:
                csv_path = self.export_results_to_csv()
                if csv_path:
                    logger.info(f"Results exported to: {csv_path}")
                else:
                    logger.warning("Failed to export results to CSV")

            # Create summary
            summary = {
                "success": True,
                "total_queries": total_queries,
                "successful": successful,
                "failed": failed,
                "success_rate": (successful / total_queries * 100) if total_queries > 0 else 0,
                "csv_exported": csv_path
            }

            logger.info(
                f"Processing complete. Success rate: {summary['success_rate']:.1f}% ({successful}/{total_queries})")
            return summary

        except Exception as e:
            logger.error(f"Error processing CSV: {str(e)}")
            return {"success": False, "error": str(e)}

    def export_results_to_csv(self, csv_filename="query_optimization_results.csv"):
        """
        Export the results to a CSV file with separate rows for each optimized query

        Args:
            csv_filename (str): Name of the CSV file to create

        Returns:
            str: Path to the created CSV file, or None if export failed
        """
        if not self.results:
            logger.warning("No results to export")
            return None

        try:
            # Create a list to store all rows
            export_data = []

            for result in self.results:
                original_query = result['original_query']
                optimized_queries = result['optimized_queries']
                row_index = result['row_index']

                # If there are optimized queries, create one row for each
                if optimized_queries:
                    for i, opt_query in enumerate(optimized_queries, 1):
                        row = {
                            'original_row_index': row_index,
                            'original_query': original_query,
                            'optimized_query_number': i,
                            'optimized_query': opt_query,
                            'total_optimized_queries': len(optimized_queries)
                        }
                        export_data.append(row)
                else:
                    # If no optimized queries, still create a row to show the original query
                    row = {
                        'original_row_index': row_index,
                        'original_query': original_query,
                        'optimized_query_number': 0,
                        'optimized_query': '',
                        'total_optimized_queries': 0
                    }
                    export_data.append(row)

            # Create DataFrame
            df = pd.DataFrame(export_data)

            # Save to CSV
            csv_path = os.path.join(self.output_dir, csv_filename)
            df.to_csv(csv_path, index=False, encoding='utf-8')

            total_rows = len(export_data)
            unique_originals = len(set(row['original_row_index'] for row in export_data))

            logger.info(f"Results exported to: {csv_path}")
            logger.info(f"Exported {total_rows} total rows from {unique_originals} original queries")

            return csv_path

        except Exception as e:
            logger.error(f"Error exporting results to CSV: {str(e)}")
            return None

    def cleanup(self):
        """Clean up temporary files"""
        for temp_file in self.temp_files:
            try:
                os.unlink(temp_file)
                logger.debug(f"Cleaned up temporary file: {temp_file}")
            except Exception as e:
                logger.warning(f"Could not clean up {temp_file}: {str(e)}")
        self.temp_files = []


def main():
    """Main function to run the script"""
    if len(sys.argv) < 2:
        print(
            "Usage: python script.py <csv_file_path> [query_column] [num_queries_or_range] [k_value] [project_directory] [prompt_file] [output_dir]")
        print("Example: python script.py queries.csv query 10 5 /path/to/js/project prompt-v1.txt /path/to/output")
        sys.exit(1)

    csv_file_path = sys.argv[1]
    query_column = sys.argv[2] if len(sys.argv) > 2 else "query"
    num_queries_or_range = sys.argv[3] if len(sys.argv) > 3 else "10"
    k_value = sys.argv[4] if len(sys.argv) > 4 else "5"
    project_directory = sys.argv[5] if len(sys.argv) > 5 else None
    prompt_file = sys.argv[6] if len(sys.argv) > 6 else "prompt-v1.txt"
    output_dir = sys.argv[7] if len(sys.argv) > 7 else None

    # Validate file exists
    if not os.path.exists(csv_file_path):
        logger.error(f"CSV file not found: {csv_file_path}")
        sys.exit(1)

    # Create processor and run
    processor = QueryProcessor(num_queries_or_range, k_value, project_directory, prompt_file=prompt_file,
                               output_dir=output_dir)

    try:
        result = processor.process_csv(csv_file_path, query_column)

        if result["success"]:
            logger.info("All processing completed successfully!")

            # Export results to CSV
            csv_path = processor.export_results_to_csv()
            if csv_path:
                logger.info(f"Results exported to: {csv_path}")
            else:
                logger.warning("Failed to export results to CSV")
        else:
            logger.error(f"Processing failed: {result.get('error', 'Unknown error')}")
            sys.exit(1)

    except KeyboardInterrupt:
        logger.info("Processing interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        sys.exit(1)
    finally:
        processor.cleanup()


# For direct usage in Python (alternative to command line)
def run_processor(csv_file_path, query_column="query", num_queries_or_range="10", k_value="5", project_directory=None,
                  api_key=None, prompt_file="prompt-v1.txt", output_dir=None):
    """
    Convenience function to run the processor directly from Python

    Args:
        csv_file_path (str): Path to the CSV file
        query_column (str): Name of the column containing queries
        num_queries_or_range (str): Hard-coded value for num_queries_or_range parameter
        k_value (str): Hard-coded value for k parameter
        project_directory (str): Path to your JS project directory (optional)
        api_key (str): Google Generative AI API key (optional)
        prompt_file (str): Name of the prompt file to use
        output_dir (str): Directory to save the results CSV (optional)

    Returns:
        dict: Summary of processing results
    """
    if not os.path.exists(csv_file_path):
        logger.error(f"CSV file not found: {csv_file_path}")
        return {"success": False, "error": f"CSV file not found: {csv_file_path}"}

    processor = QueryProcessor(num_queries_or_range, k_value, project_directory, api_key, prompt_file, output_dir)

    try:
        result = processor.process_csv(csv_file_path, query_column)

        # Export results to CSV
        if result["success"]:
            csv_path = processor.export_results_to_csv()
            result["csv_exported"] = csv_path

        return result
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return {"success": False, "error": str(e)}
    finally:
        processor.cleanup()


if __name__ == "__main__":
    main()