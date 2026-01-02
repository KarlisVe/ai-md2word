
import argparse
import sys
import os
from .parser import MarkdownParser
from .converter import DocxConverter

def main():
    parser = argparse.ArgumentParser(description="Convert Markdown with LaTeX math to Word (docx)")
    parser.add_argument("input_file", help="Path to input markdown file")
    parser.add_argument("output_file", help="Path to output docx file")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input_file):
        print(f"Error: Input file '{args.input_file}' not found.")
        sys.exit(1)
        
    try:
        print(f"Reading {args.input_file}...")
        with open(args.input_file, 'r', encoding='utf-8') as f:
            text = f.read()
            
        print("Parsing markdown and processing math...")
        parser_obj = MarkdownParser()
        tokens, math_map = parser_obj.parse(text)
        
        print("Generating DOCX...")
        converter = DocxConverter()
        converter.convert(tokens, math_map, args.output_file)
        
        print(f"Successfully created {args.output_file}")
        
    except Exception as e:
        print(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
