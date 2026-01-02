
import re
import uuid
from markdown_it import MarkdownIt

class MarkdownParser:
    def __init__(self):
        self.md = MarkdownIt('commonmark', {'breaks': False, 'html': True})
        self.math_map = {}

    def parse(self, text):
        """
        Parses markdown text, pre-processing math blocks to avoid
        them being garbled by the markdown parser.
        """
        # 1. Extract Math and replace with placeholders
        text_with_placeholders = self._extract_math(text)
        
        # 2. Parse with markdown-it-py
        tokens = self.md.parse(text_with_placeholders)
        
        return tokens, self.math_map

    def _extract_math(self, text):
        """
        Finds various LaTeX math patterns, stores them, and replaces with placeholders.
        Supported patterns:
        - Block: $$...$$, \[...\]
        - Inline: \(...\), $...$
        """
        
        # Helper to replace and store
        def replace(match, display_mode):
            math_content = match.group(1)
            # Generate a unique placeholder that plays nice with Markdown
            # We use a simple text pattern that we can detect in tokens later
            key = f"MATH_PLACEHOLDER_{uuid.uuid4().hex}"
            self.math_map[key] = {
                'content': math_content,
                'display': display_mode
            }
            return f" {key} " # Add spaces to ensure separation

        # 1. Block Math \[ ... \]
        text = re.sub(r'\\\[(.*?)\\\]', lambda m: replace(m, True), text, flags=re.DOTALL)
        
        # 2. Block Math $$ ... $$
        text = re.sub(r'\$\$(.*?)\$\$', lambda m: replace(m, True), text, flags=re.DOTALL)
        
        # 3. Inline Math \( ... \)
        text = re.sub(r'\\\((.*?)\\\)', lambda m: replace(m, False), text, flags=re.DOTALL)
        
        # 4. Inline Math $ ... $ (Careful not to match empty or spans too greedily)
        # Identifies $...$ but skips $$...$$ (already handled)
        # Pattern: (?<!\$)\$(?!\$)(.*?)(?<!\$)\$(?!\$)
        text = re.sub(r'(?<!\$)\$(?!\$)(.*?)(?<!\$)\$(?!\$)', lambda m: replace(m, False), text, flags=re.DOTALL)
        
        return text
