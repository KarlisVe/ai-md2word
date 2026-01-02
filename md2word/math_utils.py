
import latex2mathml.converter
from mathml2omml import convert as convert_mml2omml

def latex_to_omml(latex_str, display_mode=False):
    """
    Converts a LaTeX string to OMML (Office Math ML) XML string.
    
    Args:
        latex_str (str): The LaTeX equation string.
        display_mode (bool): If True, renders as block math.
        
    Returns:
        str: OMML XML string or None if conversion fails.
    """
    try:
        # 1. Convert LaTeX to MathML
        # latex2mathml currently outputs a string
        mathml = latex2mathml.converter.convert(latex_str, display="block" if display_mode else "inline")
        
        # 2. Convert MathML to OMML
        omml = convert_mml2omml(mathml)
        
        return omml
    except Exception as e:
        print(f"Error converting math: {e}")
        return None
