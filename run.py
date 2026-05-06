import json
import re
from bs4 import BeautifulSoup

def extract_structured_data(html_file_path):
    with open(html_file_path, 'r', encoding='utf-8') as f:
        soup = BeautifulSoup(f, 'html.parser')

    # 1. Extract Navigation Structure
    script_tag = soup.find('script', string=re.compile(r'window\.__myx_navigationData__'))
    nested_navigation = []
    
    if script_tag:
        script_content = script_tag.string
        match = re.search(r'window\.__myx_navigationData__\s*=\s*(\{.*?\});', script_content, re.DOTALL)
        if match:
            raw_data = json.loads(match.group(1))
            
            def build_structure(node):
                result = []
                for child in node.get('children', []):
                    item = {
                        "title": child.get('props', {}).get('title'),
                        "url": child.get('props', {}).get('url')
                    }
                    sub_children = build_structure(child)
                    if sub_children:
                        item["sub_sections"] = sub_children
                    result.append(item)
                return result
            
            nested_navigation = build_structure(raw_data)

    # 2. Extract Section Images
    # We look for <picture> tags which often contain banner images
    extracted_images = []
    for picture in soup.find_all('picture'):
        img_tag = picture.find('img')
        if img_tag and img_tag.get('src'):
            extracted_images.append({
                "url": img_tag.get('src'),
                "description": "Section Banner"
            })

    # Combine into final nested structure
    final_data = {
        "navigation": nested_navigation,
        "sections_images": extracted_images
    }
    
    return final_data

# Execute and save
data = extract_structured_data('temp.html')

with open('structured_data.json', 'w', encoding='utf-8') as json_file:
    json.dump(data, json_file, indent=4)

print("Successfully created 'structured_data.json' with navigation and images.")