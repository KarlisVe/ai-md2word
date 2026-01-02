
from docx import Document
from docx.shared import Pt, RGBColor
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from .math_utils import latex_to_omml

class DocxConverter:
    def __init__(self):
        self.doc = Document()
        
    def convert(self, tokens, math_map, output_path):
        """
        Converts parsed markdown tokens to docx using the math_map for equations.
        """
        current_paragraph = None
        list_style_stack = [] # Stack to track nested list styles
        # Possible states: 'List Bullet', 'List Number'
        
        # Helper to get current list style
        def get_current_list_period_style():
            return list_style_stack[-1] if list_style_stack else None

        # Logic: 
        # list_item_open -> prepares style for the *next* paragraph
        # paragraph_open -> creates paragraph with prepared style if applicable
        # But wait, markdown-it nesting is list -> list_item -> paragraph -> inline.
        # If we remove creation from list_item_open, we rely on paragraph_open.
        
        # State to force next paragraph to use list style
        next_para_style = None

        i = 0
        while i < len(tokens):
            token = tokens[i]
            
            if token.type == 'heading_open':
                level = int(token.tag[1:])
                current_paragraph = self.doc.add_heading(level=level)
                next_para_style = None 
                
            elif token.type == 'paragraph_open':
                # Check if we are inside a list item and this is the first paragraph
                # OR if token.hidden is True (tight list), markdown-it might not imply a visual break? 
                # Actually token.hidden usually means "don't wrap in <p>", but for Word we need a paragraph container anyway.
                
                style = next_para_style
                current_paragraph = self.doc.add_paragraph(style=style)
                
                # Reset next_para_style. 
                # If a list item has multiple paragraphs, first gets bullet, subsequent don't (usually).
                # If we wanted to support indented continuation, we'd need 'List Continue' style or manual indent.
                # For now, let's clear it so subsequent paragraphs are Normal (or we could keep indent).
                next_para_style = None 
                
            elif token.type == 'bullet_list_open':
                list_style_stack.append('List Bullet')
                
            elif token.type == 'ordered_list_open':
                list_style_stack.append('List Number')
                
            elif token.type == 'bullet_list_close':
                if list_style_stack: list_style_stack.pop()
                
            elif token.type == 'ordered_list_close':
                if list_style_stack: list_style_stack.pop()

            elif token.type == 'list_item_open':
                # We are entering a list item.
                # The next paragraph encountered should have the list style.
                next_para_style = get_current_list_period_style()
                
            elif token.type == 'inline':
                if current_paragraph is None:
                    # Fallback if inline content appears without paragraph (rare in CommonMark but possible?)
                    current_paragraph = self.doc.add_paragraph()
                self._process_inline(current_paragraph, token.content, token.children, math_map)
                
            elif token.type == 'fence' or token.type == 'code_block':
                p = self.doc.add_paragraph()
                p.style = 'Quote' 
                run = p.add_run(token.content)
                run.font.name = 'Courier New'

            i += 1
            
        self.doc.save(output_path)
        
    def _process_inline(self, paragraph, content, children, math_map):
        """
        Process inline tokens. This includes text, bold, italic, and our math placeholders.
        """
        if not children:
            # Maybe just raw text
            self._add_text_run(paragraph, content, math_map)
            return


        # Refined loop for children with state
        is_bold = False
        is_italic = False
        
        if children:
            for child in children:
                if child.type == 'strong_open':
                    is_bold = True
                elif child.type == 'strong_close':
                    is_bold = False
                elif child.type == 'em_open':
                    is_italic = True
                elif child.type == 'em_close':
                    is_italic = False
                elif child.type == 'text':
                    self._add_text_run(paragraph, child.content, math_map, is_bold, is_italic)
                elif child.type == 'code_inline':
                    run = paragraph.add_run(child.content)
                    run.font.name = 'Courier New'
                elif child.type == 'softbreak':
                    paragraph.add_run(" ")
                elif child.type == 'hardbreak':
                    # User request: "two spaces... single space"
                    # Treating hardbreak as space.
                    paragraph.add_run(" ")

    def _add_text_run(self, paragraph, text, math_map, bold=False, italic=False):
        """
        Adds text to paragraph, splitting by math placeholders.
        """
        # Split by placeholder pattern
        # Our placeholder is MATH_PLACEHOLDER_<hex>
        # We need to find them.
        
        words = text.split(" ")
        
        current_text = []
        
        for word in words:
            # Check if word contains a placeholder
            # We added spaces around placeholders in parser, so splitting by space should isolate them mostly
            # provided the parser added spaces.
            
            # Simple check:
            if word.startswith("MATH_PLACEHOLDER_") and word in math_map:
                # Flush current text
                if current_text:
                    run = paragraph.add_run(" ".join(current_text) + " ")
                    run.bold = bold
                    run.italic = italic
                    current_text = []
                
                # Insert Math
                math_info = math_map[word]
                omml = latex_to_omml(math_info['content'], math_info['display'])
                if omml:
                    self._insert_omml(paragraph, omml)
                else:
                    # Fallback if conversion failed
                    run = paragraph.add_run(f"[Math Error: {math_info['content']}] ")
                    run.font.color.rgb = RGBColor(255, 0, 0) # Red
            else:
                current_text.append(word)
                
        # Flush remaining
        if current_text:
            run = paragraph.add_run(" ".join(current_text))
            run.bold = bold
            run.italic = italic

    def _insert_omml(self, paragraph, omml_string):
        """
        Inserts OMML xml into the paragraph.
        """
        # Inject namespace if missing
        if "xmlns:m" not in omml_string:
            ns = 'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
            if "<m:oMath>" in omml_string:
                omml_string = omml_string.replace("<m:oMath>", f"<m:oMath {ns}>", 1)
            elif "<m:oMathPara>" in omml_string:
                omml_string = omml_string.replace("<m:oMathPara>", f"<m:oMathPara {ns}>", 1)
        
        # We parse it as an lxml element
        try:
            element = parse_xml(omml_string)
            paragraph._p.append(element)
        except Exception as e:
            print(f"Failed to insert OMML: {e}")

