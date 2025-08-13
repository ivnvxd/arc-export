# Arc Pinned Tabs to HTML Bookmarks Converter

## Overview

This project provides a script for converting pinned tabs in the **Arc Browser** to standard bookmarks that can be exported in multiple formats (HTML, JSON, CSV). These bookmarks can then be imported into any web browser or processed further.

This addresses the lack of a pinned tabs export feature in Arc Browser.

## Requirements

- Python 3.x
- Arc Browser installed
- Optional: tqdm library for progress bars (`pip install tqdm`)

## Installation

1. Clone the repository: `git clone git@github.com:ivnvxd/arc-export.git`
2. Navigate to the project folder: `cd arc-export`

or download using `curl`:

```sh
curl -o main.py https://raw.githubusercontent.com/ivnvxd/arc-export/main/main.py
```

## Usage

Run the `main.py` script from the command line:

```sh
python3 main.py [-h] [-s] [-o OUTPUT] [-v] [-f {html,json,csv}] [--version]

# or if there is an error:
python main.py [-h] [-s] [-o OUTPUT] [-v] [-f {html,json,csv}] [--version]
```

### Troubleshooting

If you encounter any problems, manually copy the `StorableSidebar.json` file from the `~/Library/Application Support/Arc/` directory to the project's directory and run the script again.

## Features
The script supports various command-line options for enhanced functionality:

- **Show help message and exit**
  - `-h`, `--help`

- **Silence output**
  - `-s`, `--silent`

- **Specify the output file path**
  - `-o OUTPUT`, `--output OUTPUT`

- **Enable verbose output**
  - `-v`, `--verbose`

- **Specify output format**
  - `-f {html,json,csv}`, `--format {html,json,csv}`

- **Print the git short hash and commit time**
  - `--version`

Example usage:

```sh
# Export to HTML with progress bar
python3 main.py -v -o my_bookmarks.html

# Export to JSON format
python3 main.py -f json -o my_bookmarks.json

# Export to CSV format
python3 main.py -f csv -o my_bookmarks.csv
```

![Example Usage](example.gif)

## How It Works

1. **Read JSON**: Reads the `StorableSidebar.json` file from the Arc Browser's directory *or* the project's directory.
2. **Convert Data**: Converts the JSON data into a hierarchical bookmarks dictionary.
3. **Export**: Transforms the bookmarks dictionary into the selected format (HTML, JSON, or CSV).
4. **Write Output**: Saves the file with a timestamp (if no output path is specified), allowing it to be imported into browsers or other applications.

## New Features

### Multiple Export Formats
- **HTML**: Standard Netscape bookmark format compatible with all browsers
- **JSON**: For programmatic access and further processing
- **CSV**: For easy import into spreadsheets and databases

### Progress Visualization
- Visual progress bar when converting large bookmark collections (requires tqdm)

### Improved Error Handling
- Custom exceptions with meaningful error messages
- Better validation of Arc Browser data

### Code Quality
- Comprehensive documentation with detailed docstrings
- Type annotations for better IDE support
- Unit tests for validating functionality

## Development

### Running Tests
To run the test suite:

```sh
python -m unittest test_main.py
```

## Contributions

Contributions are very welcome. Please submit a pull request or create an issue.

## Support

Thank you for using this project! If you find it helpful and would like to support my work, kindly consider buying me a coffee. Your support is greatly appreciated!

<a href="https://www.buymeacoffee.com/ivnvxd" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" style="height: 60px !important;width: 217px !important;" ></a>

And do not forget to give the project a star if you like it! :star:

## License

This project is licensed under the MIT License.
