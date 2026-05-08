import os
import re
import json

def parse_readme(file_path):
    if not os.path.exists(file_path):
        print(f"File not found: {file_path}")
        return []
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Categories are H2 headers
    skip_categories = ["简介", "最新动态", "📑 Menu", "致谢", "Star History", "Introduction", "News", "Menu", "Acknowledgments"]
    
    category_pattern = re.compile(r'^##\s+(.+)$', re.MULTILINE)
    category_matches = list(category_pattern.finditer(content))
    
    cases = []
    for i in range(len(category_matches)):
        category_name = category_matches[i].group(1).strip()
        if any(skip in category_name for skip in skip_categories):
            continue
            
        start = category_matches[i].end()
        end = category_matches[i+1].start() if i + 1 < len(category_matches) else len(content)
        category_content = content[start:end]
        
        # Pattern: ### Case 1: [Title](URL) (by [@Author](URL)) or ### Case 1: [Title](URL) (by @Author)
        case_pattern = re.compile(r'^### Case\s+(\d+):\s+\[(.*?)\]\((.*?)\)\s+\(by\s+(?:\[?@(.*?)(?:\]\(.*?\))?)\)', re.MULTILINE)
        
        for match in case_pattern.finditer(category_content):
            case_num = match.group(1)
            title = match.group(2).strip()
            tweet_url = match.group(3).strip()
            author = match.group(4).strip()
            
            tweet_id = tweet_url.split('/')[-1].split('?')[0]
            
            # Find Content Block for this case
            case_start = match.end()
            next_case = case_pattern.search(category_content, case_start)
            case_end = next_case.start() if next_case else len(category_content)
            case_block = category_content[case_start:case_end]
            
            # Extract image path
            img_match = re.search(r'<img src="(.*?)"', case_block)
            img_path = img_match.group(1) if img_match else ""
            
            # Adjust image path
            if img_path.startswith("./"):
                img_path = "repo/" + img_path[2:]
            elif img_path.startswith("images/"):
                img_path = "repo/" + img_path
            
            # Extract prompt from code block
            # Looking for: **提示词:** (or **Prompt:** in EN) followed by ```...```
            prompt = ""
            prompt_match = re.search(r'\*\*(?:提示词|Prompt):\*\*\s+```\s*(.*?)\s*```', case_block, re.DOTALL)
            if prompt_match:
                prompt = prompt_match.group(1).strip()
            
            cases.append({
                "case_num": case_num,
                "category": category_name,
                "title": title,
                "tweet_url": tweet_url,
                "tweet_id": tweet_id,
                "author": author,
                "img_path": img_path,
                "prompt": prompt
            })
            
    return cases

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_dir = os.path.dirname(script_dir)
    
    zh_readme = os.path.join(repo_dir, "README_zh-CN.md")
    en_readme = os.path.join(repo_dir, "README.md")
    json_path = os.path.join(repo_dir, "gpt_image2_prompts.json")
    output_path = os.path.join(repo_dir, "src/data.js")
    
    print(f"Base directory: {repo_dir}")
    
    print("Parsing Chinese README...")
    zh_cases = parse_readme(zh_readme)
    print(f"Found {len(zh_cases)} cases in Chinese README.")
    
    print("Parsing English README...")
    en_cases = parse_readme(en_readme)
    print(f"Found {len(en_cases)} cases in English README.")
    
    en_titles = {c['tweet_id']: c['title'] for c in en_cases}
    
    print("Loading JSON metadata...")
    metadata_map = {}
    if os.path.exists(json_path):
        with open(json_path, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
        for item in json_data:
            metadata_map[item['id']] = item
    
    final_data = []
    for case in zh_cases:
        tweet_id = case['tweet_id']
        meta = metadata_map.get(tweet_id, {})
        
        # Use prompt from JSON if available, else from README
        # JSON prompt might be the "original" one if lang matches
        prompt = meta.get("text", case['prompt'])
        
        case_obj = {
            "id": tweet_id,
            "caseNum": int(case['case_num']),
            "category": case['category'],
            "title": case['title'],
            "titleEn": en_titles.get(tweet_id, case['title']),
            "author": case['author'],
            "tweetUrl": case['tweet_url'],
            "image": case['img_path'],
            "followers": meta.get("followers", 0),
            "likeCount": meta.get("likeCount", 0),
            "viewCount": meta.get("viewCount", 0),
            "prompt": prompt
        }
        final_data.append(case_obj)
    
    print(f"Successfully merged {len(final_data)} cases.")
    
    # Verification
    case1 = next((c for c in final_data if c['caseNum'] == 1 and "人像" in c['category']), None)
    if case1:
        print(f"Verification Success: Case 1 found - {case1['title']}")
        if case1['prompt']:
            print(f"Prompt extracted: {case1['prompt'][:50]}...")
        else:
            print("Warning: Case 1 prompt is empty.")
    else:
        print("Verification Warning: Case 1 from '人像与摄影案例' not found.")
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("// Generated data file\n")
        f.write("const PROMPTS_DATA = ")
        f.write(json.dumps(final_data, indent=2, ensure_ascii=False))
        f.write(";\n\n")
        f.write("if (typeof module !== 'undefined' && module.exports) {\n")
        f.write("  module.exports = PROMPTS_DATA;\n")
        f.write("}\n")
    
    print(f"Generated {output_path}")

if __name__ == "__main__":
    main()
