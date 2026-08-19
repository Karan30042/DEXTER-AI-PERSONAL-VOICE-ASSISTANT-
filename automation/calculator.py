# automation/calculator.py
import re

# Currency Estimation Base Rate (Aap ise change bhi kar sakte hain)
USD_TO_INR_RATE = 83.5 

def evaluate_local_query(command: str) -> str:
    cmd_lower = command.lower().strip()
    
    # ==================== 1. PERCENTAGE CALCULATIONS ====================
    # Pattern A: "4500 ka 18 percent" ya "4500 of 18 %"
    pct_match_a = re.search(r'(\d+(?:\.\d+)?)\s*(?:ka|of)\s*(\d+(?:\.\d+)?)\s*(?:percent|%|pratishat)', cmd_lower)
    if pct_match_a:
        base_num = float(pct_match_a.group(1))
        percentage = float(pct_match_a.group(2))
        result = (base_num * percentage) / 100
        result_str = f"{result:.2f}".rstrip('0').rstrip('.')
        return f"Boss, {base_num} ka {percentage} percent {result_str} hota hai."

    # Pattern B: "18 percent of 4500" ya "18 % ka 4500"
    pct_match_b = re.search(r'(\d+(?:\.\d+)?)\s*(?:percent|%|pratishat)\s*(?:of|ka)\s*(\d+(?:\.\d+)?)', cmd_lower)
    if pct_match_b:
        percentage = float(pct_match_b.group(1))
        base_num = float(pct_match_b.group(2))
        result = (base_num * percentage) / 100
        result_str = f"{result:.2f}".rstrip('0').rstrip('.')
        return f"Boss, {base_num} ka {percentage} percent {result_str} hota hai."

    # ==================== 2. CURRENCY CONVERSIONS (USD <-> INR) ====================
    # USD to INR Converter (e.g., "250 USD in INR", "100 dollar to rupees")
    curr_match_usd = re.search(r'(\d+(?:\.\d+)?)\s*(usd|dollar|dollars)\s*(?:to|in|into|ko|me|mein)\s*(inr|rupee|rupees|rsc)', cmd_lower)
    if curr_match_usd:
        usd_amount = float(curr_match_usd.group(1))
        inr_amount = usd_amount * USD_TO_INR_RATE
        inr_str = f"{inr_amount:,.2f}".rstrip('0').rstrip('.')
        return f"Boss, estimation ke hisab se {usd_amount} Dollars lagbhag {inr_str} Indian Rupees honge."

    # INR to USD Converter (e.g., "5000 INR in USD", "2000 rupees to dollar")
    curr_match_inr = re.search(r'(\d+(?:\.\d+)?)\s*(inr|rupee|rupees)\s*(?:to|in|into|ko|me|mein)\s*(usd|dollar|dollars)', cmd_lower)
    if curr_match_inr:
        inr_amount = float(curr_match_inr.group(1))
        usd_amount = inr_amount / USD_TO_INR_RATE
        usd_str = f"{usd_amount:,.2f}".rstrip('0').rstrip('.')
        return f"Boss, estimation ke hisab se {inr_amount} Rupees lagbhag {usd_str} Dollars honge."

    # ==================== 3. BASIC ARITHMETIC (+, -, *, /) ====================
    # Agar numeric digit ke sath mathematics ke operators present honge
    if any(op in cmd_lower for op in ["plus", "+", "minus", "-", "divide", "divided by", "/", "into", "multiply", "*", "x"]) and re.search(r'\d+', cmd_lower):
        expr = cmd_lower
        # Normalize spoken words to operational symbols
        expr = expr.replace('into', '*').replace('multiply', '*').replace('x', '*')
        expr = expr.replace('divided by', '/').replace('divide by', '/').replace('divide', '/')
        expr = expr.replace('plus', '+').replace('minus', '-')
        
        # Security Filter: numbers aur allowed arithmetic symbols ke alawa baaki sab clean karein
        clean_expr = re.sub(r'[^0-9+\-*/().\s]', '', expr).strip()
        
        if clean_expr:
            try:
                # Safe sandbox python evaluation
                result = eval(clean_expr, {"__builtins__": None}, {})
                result_str = f"{result:.4f}".rstrip('0').rstrip('.')
                return f"Boss, calculation ka answer {result_str} hai."
            except Exception:
                pass
                
    return None




# import subprocess
# import os
# import platform

# def open_calculator():
#     try:
#         system = platform.system()
#         if system == "Windows":
#             subprocess.Popen("calc.exe")
#         elif system == "Darwin": # macOS
#             subprocess.Popen(["open", "-a", "Calculator"])
#         else: # Linux
#             subprocess.Popen("gnome-calculator")
#         return "Opening Calculator"
#     except Exception as e:
#         return f"Could not open Calculator: {str(e)}"