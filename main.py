from pipeline import Pipeline
from data_loader import DataLoader

def main():
    """Main entry point for the pipeline"""
    
    # Initialize components
    print("\n=== Pipeline Template ===\n")
    print("Initializing Pipeline and DataLoader\n")
    
    pipeline = Pipeline()
    data_loader = DataLoader()
    
    # Load input data
    items = data_loader.load_data()
    
    if not items:
        print("No items to process. Exiting.")
        return
    
    # Process each item
    print("Starting processing...\n")
    
    for item in items:
        result = pipeline.process(item)
        print(f"Result for item {item.id}:\n{result}\n")
        print("-" * 50)

if __name__ == "__main__":
    main()
