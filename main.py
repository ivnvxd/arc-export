#!/usr/bin/env python3

import argparse
import datetime
import json
import logging
import os
import subprocess
from datetime import datetime
from pathlib import Path
try:
    from tqdm import tqdm
except ImportError:
    # Fallback if tqdm is not installed
    def tqdm(iterable, **kwargs):
        return iterable


# Custom exceptions for better error handling
class ArcExportError(Exception):
    """Base exception for arc-export errors"""
    pass


class ArcFileNotFoundError(ArcExportError):
    """Exception raised when the StorableSidebar.json file cannot be found"""
    pass


class ArcFormatError(ArcExportError):
    """Exception raised when the Arc data format is unexpected or incompatible"""
    pass


class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"

    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"
    GREY = "\033[90m"

    @staticmethod
    def Background(color: str) -> str:
        return color.replace("[3", "[4", 1)


class CustomFormatter(logging.Formatter):
    time_format = f"{Colors.GREY}%(asctime)s{Colors.RESET}"
    FORMATS = {
        logging.DEBUG: f"{time_format} {Colors.BOLD}{Colors.CYAN}DEBG{Colors.RESET} %(message)s",
        logging.INFO: f"{time_format} {Colors.BOLD}{Colors.GREEN}INFO{Colors.RESET} %(message)s",
        logging.WARNING: f"{time_format} {Colors.BOLD}{Colors.YELLOW}WARN{Colors.RESET} %(message)s",
        logging.ERROR: f"{time_format} {Colors.BOLD}{Colors.RED}ERRR{Colors.RESET} %(message)s",
        logging.CRITICAL: f"{time_format} {Colors.BOLD}{Colors.Background(Colors.RED)}CRIT{Colors.RESET} %(message)s",
    }

    def format(self, record: any) -> str:
        log_fmt = self.FORMATS.get(record.levelno)
        formatter = logging.Formatter(log_fmt, datefmt="%H:%M")
        return formatter.format(record)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="reads Arc Browser JSON data, converts it to HTML, and writes the output to a specified file."
    )
    parser.add_argument("-s", "--silent", action="store_true", help="silence output")
    parser.add_argument(
        "-o", "--output", type=Path, required=False, help="specify the output file path"
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        default=False,
        help="enable verbose output",
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="print the git short hash and commit time",
    )
    parser.add_argument(
        "-f", "--format",
        type=str,
        choices=["html", "json", "csv"],
        default="html",
        help="specify the output format (html, json, or csv)"
    )

    args = parser.parse_args()

    if args.silent:
        logging.disable(logging.CRITICAL)
    else:
        setup_logging(args.verbose)

    if args.version:
        commit_hash, commit_time = get_version()
        if commit_hash is None or commit_time is None:
            logging.critical("Could not fetch Git metadata.")
            return 1
        print(
            f"{Colors.BOLD}GIT TIME{Colors.RESET} | {Colors.GREEN}{commit_time.strftime('%Y-%m-%d')}{Colors.RESET} [{Colors.YELLOW}{int(commit_time.timestamp())}{Colors.RESET}]"
        )
        print(
            f"{Colors.BOLD}GIT HASH{Colors.RESET} | {Colors.MAGENTA}{commit_hash}{Colors.RESET}"
        )
        return 0

    try:
        data: dict = read_json()
        bookmarks = process_arc_data(data)
        
        # Determine output file extension based on format
        output_path = args.output
        if output_path is not None and not output_path.suffix:
            # If output path provided but no extension, add appropriate extension
            output_path = output_path.with_suffix(f".{args.format}")
        
        # Output in selected format
        if args.format == "html":
            html: str = generate_html(bookmarks)
            output_path = write_html(html, output_path)
        elif args.format == "json":
            output_path = write_json(bookmarks, output_path)
        elif args.format == "csv":
            output_path = write_csv(bookmarks, output_path)
            
        # Display where the file was saved
        print(f"\n{Colors.BOLD}{Colors.GREEN}Success!{Colors.RESET} Bookmarks exported to: {Colors.CYAN}{output_path}{Colors.RESET}")
        logging.info(f"Bookmarks exported in {args.format.upper()} format.")
    except ArcExportError as e:
        logging.critical(f"Error: {str(e)}")
        return 1
    
    return 0


def setup_logging(is_verbose: bool) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(CustomFormatter())
    logging.basicConfig(level=logging.DEBUG, handlers=[handler])

    if is_verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    else:
        logging.getLogger().setLevel(logging.INFO)


def get_version() -> tuple[str | None, datetime | None]:
    """
    Get the git commit hash and time.
    
    Returns:
        tuple: A tuple containing the commit hash and commit time, or None for either if not available
    """
    try:
        commit_hash: str = (
            subprocess.check_output(["git", "rev-parse", "--short", "HEAD"])
            .decode("utf-8")
            .strip()
        )
        commit_time_str: str = (
            subprocess.check_output(["git", "log", "-1", "--format=%ct"])
            .decode("utf-8")
            .strip()
        )
        commit_time = datetime.fromtimestamp(int(commit_time_str))
    except Exception:
        commit_hash = None
        commit_time = None

    return commit_hash, commit_time


def read_json() -> dict:
    """
    Reads the Arc Browser sidebar JSON data from file.
    
    This function first looks for the StorableSidebar.json file in the current directory,
    and if not found, tries to locate it in the Arc Browser application data directory.
    
    Returns:
        dict: The JSON data loaded from the file
        
    Raises:
        ArcFileNotFoundError: If the StorableSidebar.json file cannot be found
    """
    logging.info("Reading JSON...")

    filename: Path = Path("StorableSidebar.json")
    if os.name == "nt":
        arc_root_parent_path: Path = Path(
            os.path.expanduser(r"~\AppData\Local\Packages")
        )
        arc_root_paths: list[Path] = [
            f
            for f in arc_root_parent_path.glob("*")
            if f.name.startswith("TheBrowserCompany.Arc")
        ]
        if len(arc_root_paths) != 1:
            raise ArcFileNotFoundError("Could not find Arc Browser installation directory")

        library_path: Path = Path(
            arc_root_paths[0].joinpath(r"LocalCache\Local\Arc")
        ).joinpath(filename)

    else:
        library_path: Path = Path(
            os.path.expanduser("~/Library/Application Support/Arc/")
        ).joinpath(filename)

    data: dict = {}

    if filename.exists():
        with filename.open("r", encoding="utf-8") as f:
            logging.debug(f"Found {filename} in current directory.")
            data = json.load(f)

    elif library_path.exists():
        with library_path.open("r", encoding="utf-8") as f:
            logging.debug(f"Found {filename} in Library directory.")
            data = json.load(f)

    else:
        logging.critical(
            '> File not found. Look for the "StorableSidebar.json" '
            '  file within the "~/Library/Application Support/Arc/" folder.'
        )
        raise ArcFileNotFoundError("StorableSidebar.json file not found")

    return data


def convert_json_to_html(json_data: dict) -> dict:
    """
    Converts Arc Browser JSON data to a bookmarks dictionary structure.
    
    Args:
        json_data: The JSON data from Arc Browser
        
    Returns:
        dict: A dictionary structure of bookmarks
    """
    containers: list = json_data["sidebar"]["containers"]
    try:
        target: int = next(i + 1 for i, c in enumerate(containers) if "global" in c)
    except StopIteration:
        raise ArcFormatError("No container with 'global' found in the sidebar data")

    spaces: dict = get_spaces(json_data["sidebar"]["containers"][target]["spaces"])
    items: list = json_data["sidebar"]["containers"][target]["items"]

    bookmarks: dict = convert_to_bookmarks(spaces, items)
    
    return bookmarks


def process_arc_data(json_data: dict) -> dict:
    """
    Process the Arc Browser JSON data and return bookmarks structure.
    
    Args:
        json_data: The JSON data from Arc Browser
        
    Returns:
        dict: A dictionary structure of bookmarks
    """
    return convert_json_to_html(json_data)  # Keeping the function name for backward compatibility


def generate_html(bookmarks: dict) -> str:
    """
    Converts a bookmarks dictionary to HTML format.
    
    Args:
        bookmarks: Dictionary containing bookmarks data
        
    Returns:
        str: HTML content with bookmarks
    """
    logging.info("Converting bookmarks to HTML...")

    html_str: str = """<!DOCTYPE NETSCAPE-Bookmark-file-1>
<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">
<TITLE>Bookmarks</TITLE>
<H1>Bookmarks</H1>
<DL><p>"""

    def traverse_dict(d: dict, html_str: str, level: int) -> str:
        indent: str = "\t" * level
        for item in d:
            if item["type"] == "folder":
                html_str += f"\n{indent}<DT><H3>{item['title']}</H3>"
                html_str += f"\n{indent}<DL><p>"
                html_str = traverse_dict(item["children"], html_str, level + 1)
                html_str += f"\n{indent}</DL><p>"
            elif item["type"] == "bookmark":
                html_str += f"\n{indent}<DT><A HREF=\"{item['url']}\">{item['title']}</A>"
        return html_str

    html_str = traverse_dict(bookmarks["bookmarks"], html_str, 1)
    html_str += "\n</DL><p>"

    logging.debug("HTML converted.")

    return html_str


def write_json(bookmarks: dict, output: Path = None) -> None:
    """
    Writes bookmarks to a JSON file.
    
    Args:
        bookmarks: Dictionary containing bookmarks data
        output: Path to the output file, or None to use default naming
    """
    logging.info("Writing JSON...")

    if output is not None:
        output_file: Path = output
    else:
        current_date: str = datetime.now().strftime("%Y_%m_%d")
        output_file: Path = Path("arc_bookmarks_" + current_date).with_suffix(".json")

    with output_file.open("w", encoding="utf-8") as f:
        json.dump(bookmarks, f, indent=2, ensure_ascii=False)

    logging.debug(f"JSON written to {output_file}.")


def write_csv(bookmarks: dict, output: Path = None) -> None:
    """
    Writes bookmarks to a CSV file.
    
    Args:
        bookmarks: Dictionary containing bookmarks data
        output: Path to the output file, or None to use default naming
    """
    logging.info("Writing CSV...")
    
    import csv
    
    if output is not None:
        output_file: Path = output
    else:
        current_date: str = datetime.now().strftime("%Y_%m_%d")
        output_file: Path = Path("arc_bookmarks_" + current_date).with_suffix(".csv")
    
    with output_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Title", "URL", "Folder"])
        
        def traverse_bookmarks(items, folder_path=""):
            for item in items:
                if item["type"] == "folder":
                    new_path = f"{folder_path}/{item['title']}" if folder_path else item["title"]
                    traverse_bookmarks(item["children"], new_path)
                elif item["type"] == "bookmark":
                    writer.writerow([item["title"], item["url"], folder_path])
        
        traverse_bookmarks(bookmarks["bookmarks"])
    
    logging.debug(f"CSV written to {output_file}.")


def get_spaces(spaces: list) -> dict:
    logging.info("Getting spaces...")

    spaces_names: dict = {"pinned": {}, "unpinned": {}}
    spaces_count: int = 0
    n: int = 1

    for space in spaces:
        if "title" in space:
            title: str = space["title"]
        else:
            title: str = "Space " + str(n)
            n += 1

        # Improved method to determine if a space is pinned
        if isinstance(space, dict):
            if is_space_pinned(space):
                container_id = get_container_id(space)
                if container_id:
                    spaces_names["pinned"][container_id] = title
                    spaces_count += 1
            else:
                container_id = get_container_id(space)
                if container_id:
                    spaces_names["unpinned"][container_id] = title
                    spaces_count += 1

    logging.debug(f"Found {spaces_count} spaces.")
    return spaces_names


def is_space_pinned(space: dict) -> bool:
    """
    Determines if a space is pinned using a more robust method.
    
    Args:
        space: Dictionary containing space data
        
    Returns:
        bool: True if the space is pinned, False otherwise
    """
    # First, check if pinStatus is directly available
    if "pinStatus" in space and space["pinStatus"] == "pinned":
        return True
        
    # Legacy method using container IDs
    if "newContainerIDs" in space:
        containers = space["newContainerIDs"]
        for i in range(len(containers) - 1):
            if isinstance(containers[i], dict) and "pinned" in containers[i]:
                return True
                
    return False


def get_container_id(space: dict) -> str | None:
    """
    Extracts the container ID for a space.
    
    Args:
        space: Dictionary containing space data
        
    Returns:
        str: Container ID if found, None otherwise
    """
    if "newContainerIDs" not in space:
        return None
        
    containers = space["newContainerIDs"]
    for i in range(len(containers) - 1):
        if isinstance(containers[i], dict):
            if ("pinned" in containers[i] or "unpinned" in containers[i]) and i + 1 < len(containers):
                return str(containers[i + 1])
                
    return None


def convert_to_bookmarks(spaces: dict, items: list) -> dict:
    """
    Converts Arc Browser spaces and items to a bookmarks dictionary structure.
    
    This function traverses the Arc Browser data structure, extracting bookmark
    information from pinned spaces, and organizing them into a hierarchical structure.
    It uses a recursive approach to handle nested folders.
    
    Args:
        spaces: Dictionary of space information from Arc Browser
        items: List of item data from Arc Browser
        
    Returns:
        dict: A structured dictionary of bookmarks organized by space
    """
    logging.info("Converting to bookmarks...")

    bookmarks: dict = {"bookmarks": []}
    bookmarks_count: int = 0
    item_dict: dict = {item["id"]: item for item in items if isinstance(item, dict)}

    def recurse_into_children(parent_id: str) -> list:
        nonlocal bookmarks_count
        children: list = []
        child_items = [item for item_id, item in item_dict.items() if item.get("parentID") == parent_id]
        
        for item in child_items:
            if "data" in item and "tab" in item["data"]:
                children.append(
                    {
                        "title": item.get("title", None)
                        or item["data"]["tab"].get("savedTitle", ""),
                        "type": "bookmark",
                        "url": item["data"]["tab"].get("savedURL", ""),
                    }
                )
                bookmarks_count += 1
            elif "title" in item:
                child_folder: dict = {
                    "title": item["title"],
                    "type": "folder",
                    "children": recurse_into_children(item["id"]),
                }
                children.append(child_folder)
        return children

    # Use progress bar for better user experience with large space collections
    for space_id, space_name in tqdm(spaces["pinned"].items(), desc="Converting spaces", disable=logging.root.level > logging.INFO):
        space_folder: dict = {
            "title": space_name,
            "type": "folder",
            "children": recurse_into_children(space_id),
        }
        bookmarks["bookmarks"].append(space_folder)

    logging.debug(f"Found {bookmarks_count} bookmarks.")

    return bookmarks


def convert_bookmarks_to_html(bookmarks: dict) -> str:
    logging.info("Converting bookmarks to HTML...")

    html_str: str = """<!DOCTYPE NETSCAPE-Bookmark-file-1>
<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">
<TITLE>Bookmarks</TITLE>
<H1>Bookmarks</H1>
<DL><p>"""

    def traverse_dict(d: dict, html_str: str, level: int) -> str:
        indent: str = "\t" * level
        for item in d:
            if item["type"] == "folder":
                html_str += f'\n{indent}<DT><H3>{item["title"]}</H3>'
                html_str += f"\n{indent}<DL><p>"
                html_str = traverse_dict(item["children"], html_str, level + 1)
                html_str += f"\n{indent}</DL><p>"
            elif item["type"] == "bookmark":
                html_str += f'\n{indent}<DT><A HREF="{item["url"]}">{item["title"]}</A>'
        return html_str

    html_str = traverse_dict(bookmarks["bookmarks"], html_str, 1)
    html_str += "\n</DL><p>"

    logging.debug("HTML converted.")

    return html_str


def write_html(html_content: str, output: Path | None = None) -> Path:
    """
    Writes HTML content to a file.
    
    Args:
        html_content: The HTML content to write
        output: Optional path to the output file. If None, a default name is generated.
        
    Returns:
        Path: The path where the HTML file was written
    """
    logging.info("Writing HTML...")

    if output is not None:
        output_file: Path = output
    else:
        current_date: str = datetime.now().strftime("%Y_%m_%d")
        output_file: Path = Path("arc_bookmarks_" + current_date).with_suffix(".html")

    with output_file.open("w", encoding="utf-8") as f:
        f.write(html_content)

    logging.debug(f"HTML written to {output_file}.")
    
    return output_file


def write_json(bookmarks: dict, output: Path | None = None) -> Path:
    """
    Writes bookmarks to a JSON file.
    
    Args:
        bookmarks: Dictionary containing bookmarks data
        output: Path to the output file, or None to use default naming
        
    Returns:
        Path: The path where the JSON file was written
    """
    logging.info("Writing JSON...")

    if output is not None:
        output_file: Path = output
    else:
        current_date: str = datetime.now().strftime("%Y_%m_%d")
        output_file: Path = Path("arc_bookmarks_" + current_date).with_suffix(".json")

    with output_file.open("w", encoding="utf-8") as f:
        json.dump(bookmarks, f, indent=2, ensure_ascii=False)

    logging.debug(f"JSON written to {output_file}.")
    
    return output_file


def write_csv(bookmarks: dict, output: Path | None = None) -> Path:
    """
    Writes bookmarks to a CSV file.
    
    Args:
        bookmarks: Dictionary containing bookmarks data
        output: Path to the output file, or None to use default naming
        
    Returns:
        Path: The path where the CSV file was written
    """
    logging.info("Writing CSV...")
    
    import csv
    
    if output is not None:
        output_file: Path = output
    else:
        current_date: str = datetime.now().strftime("%Y_%m_%d")
        output_file: Path = Path("arc_bookmarks_" + current_date).with_suffix(".csv")
    
    with output_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Title", "URL", "Folder"])
        
        def traverse_bookmarks(items, folder_path=""):
            for item in items:
                if item["type"] == "folder":
                    new_path = f"{folder_path}/{item['title']}" if folder_path else item["title"]
                    traverse_bookmarks(item["children"], new_path)
                elif item["type"] == "bookmark":
                    writer.writerow([item["title"], item["url"], folder_path])
        
        traverse_bookmarks(bookmarks["bookmarks"])
    
    logging.debug(f"CSV written to {output_file}.")
    
    return output_file


if __name__ == "__main__":
    main()
