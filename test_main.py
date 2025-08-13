#!/usr/bin/env python3

import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch, mock_open

# Import the functions to test
from main import (
    read_json,
    convert_to_bookmarks,
    generate_html,
    is_space_pinned,
    get_container_id,
    process_arc_data,
    write_html,
    write_json,
    write_csv,
    ArcFileNotFoundError,
    ArcFormatError
)


class TestArcExport(unittest.TestCase):
    """Test cases for the Arc Export utility"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Sample JSON data for testing
        self.sample_json = {
            "sidebar": {
                "containers": [
                    {"global": True},
                    {
                        "spaces": [
                            {
                                "title": "Test Space",
                                "newContainerIDs": [
                                    {"pinned": True},
                                    "space123"
                                ]
                            }
                        ],
                        "items": [
                            {
                                "id": "item1",
                                "parentID": "space123",
                                "title": "Test Bookmark",
                                "data": {
                                    "tab": {
                                        "savedTitle": "Test Title",
                                        "savedURL": "https://example.com"
                                    }
                                }
                            }
                        ]
                    }
                ]
            }
        }
        
    @patch('builtins.open', new_callable=mock_open, read_data=json.dumps({"sidebar": {"containers": []}}))
    @patch('pathlib.Path.exists')
    def test_read_json_file_exists(self, mock_exists, mock_file):
        """Test read_json when file exists in current directory"""
        # Setup the mock
        mock_exists.return_value = True
        
        # Call the function
        result = read_json()
        
        # Verify the result
        self.assertEqual(result, {"sidebar": {"containers": []}})
        mock_exists.assert_called()
        mock_file.assert_called()
    
    @patch('pathlib.Path.exists')
    def test_read_json_file_not_found(self, mock_exists):
        """Test read_json when file doesn't exist"""
        # Setup the mock
        mock_exists.return_value = False
        
        # Verify the exception is raised
        with self.assertRaises(ArcFileNotFoundError):
            read_json()
    
    def test_is_space_pinned(self):
        """Test is_space_pinned function"""
        # Test with pinned space
        pinned_space = {
            "newContainerIDs": [{"pinned": True}, "space123"]
        }
        self.assertTrue(is_space_pinned(pinned_space))
        
        # Test with unpinned space
        unpinned_space = {
            "newContainerIDs": [{"unpinned": True}, "space456"]
        }
        self.assertFalse(is_space_pinned(unpinned_space))
        
        # Test with pinStatus attribute
        modern_pinned_space = {
            "pinStatus": "pinned"
        }
        self.assertTrue(is_space_pinned(modern_pinned_space))
    
    def test_get_container_id(self):
        """Test get_container_id function"""
        # Test with valid space
        space = {
            "newContainerIDs": [{"pinned": True}, "space123"]
        }
        self.assertEqual(get_container_id(space), "space123")
        
        # Test with invalid space
        invalid_space = {
            "newContainerIDs": []
        }
        self.assertIsNone(get_container_id(invalid_space))
        
        # Test with missing newContainerIDs
        missing_ids_space = {}
        self.assertIsNone(get_container_id(missing_ids_space))
    
    def test_generate_html(self):
        """Test generate_html function"""
        # Test with simple bookmarks structure
        bookmarks = {
            "bookmarks": [
                {
                    "title": "Test Folder",
                    "type": "folder",
                    "children": [
                        {
                            "title": "Test Bookmark",
                            "type": "bookmark",
                            "url": "https://example.com"
                        }
                    ]
                }
            ]
        }
        
        html = generate_html(bookmarks)
        
        # Verify HTML contains folder and bookmark
        self.assertIn("<H3>Test Folder</H3>", html)
        self.assertIn("<A HREF=\"https://example.com\">Test Bookmark</A>", html)
        
    @patch('builtins.open', new_callable=mock_open)
    @patch('pathlib.Path.open')
    def test_write_functions_return_path(self, mock_open, _):
        """Test that write functions return the correct path"""
        # Test write_html
        output_path = write_html("test content", Path("test.html"))
        self.assertEqual(output_path, Path("test.html"))
        
        # Test write_json
        bookmarks = {"bookmarks": []}
        output_path = write_json(bookmarks, Path("test.json"))
        self.assertEqual(output_path, Path("test.json"))
        
        # Test write_csv
        output_path = write_csv(bookmarks, Path("test.csv"))
        self.assertEqual(output_path, Path("test.csv"))


if __name__ == '__main__':
    unittest.main()
