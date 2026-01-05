import json
from pathlib import Path
from config import Settings
from models import InputData

class DataLoader:
    """Loads and validates input data from JSONL files"""
    
    def __init__(self):
        self.data_path = Path(Settings.input_data_path)
        self.file = self.data_path / Settings.input_file_name
    
    def load_data(self) -> list[InputData]:
        """Load and validate data from JSONL file"""
        items = []
        
        try:
            with open(self.file, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        item_data = json.loads(line)
                        item = InputData(**item_data)
                        items.append(item)
            
            print(f"\nSuccessfully loaded {len(items)} items.\n")
            return items
            
        except FileNotFoundError:
            print(f"File not found: {self.file}")
            return []
        except Exception as e:
            print(f"Error loading data: {e}")
            return []
