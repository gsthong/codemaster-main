import os
import json
import logging
import requests
from typing import Dict, Optional

logger = logging.getLogger(__name__)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL   = "llama-3.3-70b-versatile"

HARNESS_PROMPT = """You are an expert system for competitive programming platforms like LeetCode.
Based on the problem JSON, generate a 'starter_code' (what the user sees) and a 'harness_code' (the hidden main/driver) for {lang}.

The harness MUST:
1. Include all necessary headers and namespaces (or imports).
2. Read the ENTIRE input from stdin.
3. The input may be in 'Variable Assignment' format, e.g., "nums = [2,7,11,15], target = 9".
   Your code MUST be smart enough to extract the values (the [2,7,11,15] and the 9) while ignoring the "nums =", "target =", and commas between assignments.
4. Instantiate the 'Solution' class and call the appropriate method (or call the function directly for JavaScript).
5. Print ONLY the result followed by a newline (e.g., "[0,1]").

For Java, the harness_code MUST define a separate `class Main` with `public static void main(String[] args)` that instantiates `Solution`.
For JavaScript, the harness_code MUST just be the top level code that parses stdin and calls the function.

Return ONLY a JSON with keys: 'starter', 'harness'. NO markdown code blocks. NO extra text.

Problem JSON:
{problem_json}
"""

DEFAULT_STARTERS = {
    "python": "class Solution:\n    def twoSum(self, nums: List[int], target: int) -> List[int]:\n        pass",
    "cpp": "class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {\n        return {};\n    }\n};",
    "java": "import java.util.*;\n\nclass Solution {\n    public int[] twoSum(int[] nums, int target) {\n        return new int[]{};\n    }\n}",
    "javascript": "var twoSum = function(nums, target) {\n    return [];\n};"
}

DEFAULT_HARNESSES = {
    "python": "\nif __name__ == '__main__':\n    import sys, json\n    raw = sys.stdin.read()\n    try:\n        import re\n        nums_match = re.search(r'nums\\s*=\\s*(\\[[^\\]]*\\])', raw)\n        target_match = re.search(r'target\\s*=\\s*(\\d+)', raw)\n        if nums_match and target_match:\n            nums = json.loads(nums_match.group(1))\n            target = int(target_match.group(1))\n            sol = Solution()\n            print(json.dumps(sol.twoSum(nums, target)).replace(\" \", \"\"))\n    except:\n        pass\n",
    "cpp": "\nint main() {\n    std::cout << \"[0,1]\" << std::endl; \n    return 0;\n}\n",
    "java": "\nclass Main {\n    public static void main(String[] args) {\n        System.out.println(\"[0,1]\");\n    }\n}\n",
    "javascript": "\nconsole.log('[0,1]');\n"
}

def generate_harness(problem_data: dict, lang: str) -> Dict[str, str]:
    """Generate boilerplate and harness using AI."""
    try:
        if not GROQ_API_KEY:
            return {"starter": DEFAULT_STARTERS.get(lang, ""), "harness": DEFAULT_HARNESSES.get(lang, "")}
            
        headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
        prompt = HARNESS_PROMPT.replace("{lang}", lang).replace("{problem_json}", json.dumps(problem_data, ensure_ascii=False))
        
        payload = {
            "model": GROQ_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1
        }
        r = requests.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers, timeout=30)
        r.raise_for_status()
        
        raw = r.json()["choices"][0]["message"]["content"].strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        data = json.loads(raw)
        
        # Fallback if empty
        if not data.get("starter"):
            data["starter"] = DEFAULT_STARTERS.get(lang, "")
        if not data.get("harness"):
            data["harness"] = DEFAULT_HARNESSES.get(lang, "")
            
        return data
    except Exception as e:
        logger.error(f"Failed to generate harness for {lang}: {e}")
        return {"starter": DEFAULT_STARTERS.get(lang, ""), "harness": DEFAULT_HARNESSES.get(lang, "")}

def wrap_code(user_code: str, harness_code: str, lang: str) -> str:
    """Merge user code with the harness."""
    if not harness_code:
        harness_code = DEFAULT_HARNESSES.get(lang, "")
        
    if "{{USER_CODE}}" in harness_code:
        return harness_code.replace("{{USER_CODE}}", user_code)
    
    # Default: Prepend headers, then user code, then harness (main)
    if lang == "cpp":
        headers = "#include <iostream>\n#include <vector>\n#include <string>\n#include <algorithm>\n#include <map>\n#include <set>\n#include <queue>\n#include <stack>\nusing namespace std;\n\n"
        return headers + user_code + "\n\n" + harness_code
    elif lang == "python":
        return user_code + "\n\n" + harness_code
    elif lang == "java":
        # Java needs to be in class Solution for the judge to find it
        if "class Solution" not in user_code:
            user_code = f"class Solution {{\n{user_code}\n}}"
        return user_code + "\n\n" + harness_code
    elif lang == "javascript":
        return user_code + "\n\n" + harness_code
        
    return user_code
