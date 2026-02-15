#!/usr/bin/env python3
"""
Hugo to Ghost Migration Script
Converts Hugo markdown posts to Ghost JSON import format
"""

import os
import json
import re
import time
from pathlib import Path
from datetime import datetime, date
try:
    import tomllib
except ImportError:
    import tomli as tomllib
from typing import Dict, List, Any, Optional

class HugoToGhost:
    def __init__(self, content_dir: str = "content"):
        self.content_dir = Path(content_dir)
        self.posts = []
        self.tags = {}
        self.tag_id_counter = 1
        self.post_id_counter = 1
        self.posts_tags = []

    def parse_yaml_simple(self, yaml_text: str) -> Dict[str, Any]:
        """Simple YAML parser for Hugo front matter (handles common cases)"""
        result = {}
        current_key = None
        current_list = None

        for line in yaml_text.split('\n'):
            line = line.rstrip()
            if not line or line.startswith('#'):
                continue

            # Handle list items
            if line.startswith('  - ') or line.startswith('- '):
                item = line.strip('- ').strip()
                if current_list is not None:
                    current_list.append(item)
                continue

            # Handle key-value pairs
            if ':' in line and not line.startswith(' '):
                parts = line.split(':', 1)
                key = parts[0].strip()
                value = parts[1].strip() if len(parts) > 1 else ''

                # Remove quotes
                if value.startswith('"') and value.endswith('"'):
                    value = value[1:-1]
                elif value.startswith("'") and value.endswith("'"):
                    value = value[1:-1]

                # Check if this starts a list
                if not value:
                    current_key = key
                    current_list = []
                    result[key] = current_list
                else:
                    result[key] = value
                    current_key = key
                    current_list = None

        return result

    def parse_front_matter(self, content: str) -> tuple[Dict[str, Any], str]:
        """Parse YAML or TOML front matter from markdown content"""
        # Check for YAML front matter
        yaml_match = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)$', content, re.DOTALL)
        if yaml_match:
            try:
                front_matter = self.parse_yaml_simple(yaml_match.group(1))
                body = yaml_match.group(2)
                return front_matter or {}, body
            except Exception as e:
                print(f"YAML parsing error: {e}")
                return {}, content

        # Check for TOML front matter
        toml_match = re.match(r'^\+\+\+\s*\n(.*?)\n\+\+\+\s*\n(.*)$', content, re.DOTALL)
        if toml_match:
            try:
                front_matter = tomllib.loads(toml_match.group(1))
                body = toml_match.group(2)
                return front_matter or {}, body
            except Exception as e:
                print(f"TOML parsing error: {e}")
                return {}, content

        # No front matter found
        return {}, content

    def markdown_to_html(self, markdown: str) -> str:
        """Convert markdown to HTML"""
        html = markdown

        # Headers
        html = re.sub(r'^##### (.*?)$', r'<h5>\1</h5>', html, flags=re.MULTILINE)
        html = re.sub(r'^#### (.*?)$', r'<h4>\1</h4>', html, flags=re.MULTILINE)
        html = re.sub(r'^### (.*?)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
        html = re.sub(r'^## (.*?)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
        html = re.sub(r'^# (.*?)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)

        # Bold and italic
        html = re.sub(r'\*\*\*(.+?)\*\*\*', r'<strong><em>\1</em></strong>', html)
        html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)
        html = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html)
        html = re.sub(r'___(.+?)___', r'<strong><em>\1</em></strong>', html)
        html = re.sub(r'__(.+?)__', r'<strong>\1</strong>', html)
        html = re.sub(r'_(.+?)_', r'<em>\1</em>', html)

        # Links [text](url)
        html = re.sub(r'\[([^\]]+)\]\(([^\)]+)\)', r'<a href="\2">\1</a>', html)

        # Images ![alt](url)
        html = re.sub(r'!\[([^\]]*)\]\(([^\)]+)\)', r'<img src="\2" alt="\1">', html)

        # Code blocks ```
        def replace_code_block(match):
            code = match.group(2)
            lang = match.group(1) or ''
            return f'<pre><code class="language-{lang}">{code}</code></pre>'
        html = re.sub(r'```(\w+)?\n(.*?)```', replace_code_block, html, flags=re.DOTALL)

        # Inline code `code`
        html = re.sub(r'`([^`]+)`', r'<code>\1</code>', html)

        # Blockquotes
        lines = html.split('\n')
        in_blockquote = False
        processed_lines = []
        blockquote_content = []

        for line in lines:
            if line.startswith('> '):
                if not in_blockquote:
                    in_blockquote = True
                    blockquote_content = []
                blockquote_content.append(line[2:])
            else:
                if in_blockquote:
                    processed_lines.append('<blockquote>' + '<br>'.join(blockquote_content) + '</blockquote>')
                    in_blockquote = False
                    blockquote_content = []
                processed_lines.append(line)

        if in_blockquote:
            processed_lines.append('<blockquote>' + '<br>'.join(blockquote_content) + '</blockquote>')

        html = '\n'.join(processed_lines)

        # Lists
        lines = html.split('\n')
        processed_lines = []
        in_ul = False
        in_ol = False

        for line in lines:
            # Unordered list
            if re.match(r'^[\*\-\+]\s+', line):
                if not in_ul:
                    if in_ol:
                        processed_lines.append('</ol>')
                        in_ol = False
                    processed_lines.append('<ul>')
                    in_ul = True
                item = re.sub(r'^[\*\-\+]\s+', '', line)
                processed_lines.append(f'<li>{item}</li>')
            # Ordered list
            elif re.match(r'^\d+\.\s+', line):
                if not in_ol:
                    if in_ul:
                        processed_lines.append('</ul>')
                        in_ul = False
                    processed_lines.append('<ol>')
                    in_ol = True
                item = re.sub(r'^\d+\.\s+', '', line)
                processed_lines.append(f'<li>{item}</li>')
            else:
                if in_ul:
                    processed_lines.append('</ul>')
                    in_ul = False
                if in_ol:
                    processed_lines.append('</ol>')
                    in_ol = False
                processed_lines.append(line)

        if in_ul:
            processed_lines.append('</ul>')
        if in_ol:
            processed_lines.append('</ol>')

        html = '\n'.join(processed_lines)

        # Horizontal rules
        html = re.sub(r'^---$', '<hr>', html, flags=re.MULTILINE)
        html = re.sub(r'^\*\*\*$', '<hr>', html, flags=re.MULTILINE)

        # Paragraphs - wrap non-HTML lines in <p> tags
        lines = html.split('\n')
        processed_lines = []
        in_paragraph = False
        paragraph_lines = []

        for line in lines:
            stripped = line.strip()
            # Check if line is HTML or empty
            is_html = (stripped.startswith('<') or stripped == '' or
                      '{{<' in stripped or '{{%' in stripped)

            if is_html or stripped == '':
                if in_paragraph:
                    processed_lines.append('<p>' + ' '.join(paragraph_lines) + '</p>')
                    paragraph_lines = []
                    in_paragraph = False
                processed_lines.append(line)
            else:
                if not in_paragraph:
                    in_paragraph = True
                paragraph_lines.append(stripped)

        if in_paragraph:
            processed_lines.append('<p>' + ' '.join(paragraph_lines) + '</p>')

        html = '\n'.join(processed_lines)

        return html

    def convert_shortcodes_to_html(self, content: str) -> str:
        """Convert Hugo shortcodes to HTML"""

        # Convert fancybox shortcode to figure with image
        # {{< fancybox "path" "file" "caption" "gallery" >}}
        def replace_fancybox(match):
            parts = re.findall(r'"([^"]*)"', match.group(0))
            if len(parts) >= 2:
                path = parts[0].rstrip('/')
                file = parts[1]
                caption = parts[2] if len(parts) > 2 else ""

                img_url = f"{path}/{file}" if path else file

                if caption:
                    return f'<figure><img src="{img_url}" alt="{caption}"><figcaption>{caption}</figcaption></figure>'
                else:
                    return f'<img src="{img_url}" alt="">'
            return match.group(0)

        content = re.sub(r'\{\{<\s*fancybox\s+[^>]+>\}\}', replace_fancybox, content)

        # Convert fbgallery shortcode to multiple images
        # {{< fbgallery "path" "gallery" "img1.jpg" "img2.jpg" >}}
        def replace_fbgallery(match):
            parts = re.findall(r'"([^"]*)"', match.group(0))
            if len(parts) >= 3:
                path = parts[0].rstrip('/')
                gallery = parts[1]
                images = parts[2:]

                html = '<div class="gallery">\n'
                for img in images:
                    # Handle caption with | separator
                    if '|' in img:
                        img_file, caption = img.split('|', 1)
                        img_url = f"{path}/{img_file.strip()}"
                        html += f'<figure><img src="{img_url}" alt="{caption}"><figcaption>{caption}</figcaption></figure>\n'
                    else:
                        img_url = f"{path}/{img}"
                        html += f'<img src="{img_url}" alt="">\n'
                html += '</div>'
                return html
            return match.group(0)

        content = re.sub(r'\{\{<\s*fbgallery\s+[^>]+>\}\}', replace_fbgallery, content)

        # Convert youtube shortcode to iframe
        # {{< youtube VIDEO_ID >}}
        def replace_youtube(match):
            video_id = match.group(1).strip()
            return f'<iframe width="560" height="315" src="https://www.youtube.com/embed/{video_id}" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>'

        content = re.sub(r'\{\{<\s*youtube\s+([^\s>]+)\s*>\}\}', replace_youtube, content)

        # Convert tweet shortcode to blockquote placeholder
        # {{< tweet user TWEET_ID >}}
        def replace_tweet(match):
            parts = match.group(1).strip().split()
            if len(parts) >= 2:
                user = parts[0]
                tweet_id = parts[1]
                return f'<blockquote class="twitter-tweet"><p>Tweet from @{user}</p><a href="https://twitter.com/{user}/status/{tweet_id}">View on Twitter</a></blockquote>'
            return match.group(0)

        content = re.sub(r'\{\{<\s*tweet\s+([^>]+)>\}\}', replace_tweet, content)

        return content

    def get_tag_id(self, tag_name: str) -> str:
        """Get or create tag ID for a tag name"""
        if tag_name not in self.tags:
            tag_id = str(self.tag_id_counter)
            self.tags[tag_name] = {
                "id": tag_id,
                "name": tag_name,
                "slug": self.slugify(tag_name),
                "description": ""
            }
            self.tag_id_counter += 1
        return self.tags[tag_name]["id"]

    def slugify(self, text: str) -> str:
        """Convert text to URL-friendly slug"""
        # Convert to lowercase and replace spaces with hyphens
        slug = text.lower().strip()
        slug = re.sub(r'[^\w\s-]', '', slug)
        slug = re.sub(r'[-\s]+', '-', slug)
        return slug

    def parse_date(self, date_value) -> int:
        """Parse date to timestamp in milliseconds"""
        if isinstance(date_value, datetime):
            return int(date_value.timestamp() * 1000)
        elif isinstance(date_value, date):
            # Handle date objects from TOML (without time component)
            dt = datetime.combine(date_value, datetime.min.time())
            return int(dt.timestamp() * 1000)
        elif isinstance(date_value, str):
            # Try parsing ISO format
            try:
                dt = datetime.fromisoformat(date_value.replace('Z', '+00:00'))
                return int(dt.timestamp() * 1000)
            except:
                pass
            # Try other common formats
            for fmt in ['%Y-%m-%d', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S']:
                try:
                    dt = datetime.strptime(date_value, fmt)
                    return int(dt.timestamp() * 1000)
                except:
                    pass
        return int(time.time() * 1000)

    def process_markdown_file(self, file_path: Path):
        """Process a single markdown file and add to posts"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            front_matter, body = self.parse_front_matter(content)

            if not front_matter:
                print(f"Warning: No front matter in {file_path}")
                return

            # Skip drafts
            if front_matter.get('draft', False):
                print(f"Skipping draft: {file_path}")
                return

            # Convert content: markdown to HTML, then shortcodes
            html_content = self.markdown_to_html(body)
            html_content = self.convert_shortcodes_to_html(html_content)

            # Create post object
            post_id = str(self.post_id_counter)
            self.post_id_counter += 1

            title = front_matter.get('title', file_path.stem)

            # Extract slug from Hugo's url field if available, otherwise use slug field or generate
            slug = None
            if 'url' in front_matter:
                # Hugo URL format: /2023/12/10/post-slug/ or /post-slug/
                url = front_matter['url'].strip('/')
                # Get the last part of the path as the slug
                slug = url.split('/')[-1] if url else None

            if not slug:
                slug = front_matter.get('slug', self.slugify(title))

            # Extract date
            date_value = front_matter.get('date')
            created_at = self.parse_date(date_value) if date_value else int(time.time() * 1000)

            # Get featured image
            feature_image = front_matter.get('featured_image') or front_matter.get('image', '')
            if isinstance(front_matter.get('images'), list) and front_matter['images']:
                feature_image = front_matter['images'][0]

            # Create mobiledoc format (Ghost's native format)
            # Wrap HTML in a simple mobiledoc structure
            mobiledoc = {
                "version": "0.3.1",
                "atoms": [],
                "cards": [["html", {"cardName": "html", "html": html_content}]],
                "markups": [],
                "sections": [[10, 0]]
            }

            mobiledoc_str = json.dumps(mobiledoc)

            # Create post
            post = {
                "id": post_id,
                "title": title,
                "slug": slug,
                "mobiledoc": mobiledoc_str,
                "html": html_content,
                "feature_image": feature_image if feature_image else None,
                "featured": False,
                "page": False,
                "status": "published",
                "visibility": "public",
                "created_at": created_at,
                "updated_at": created_at,
                "published_at": created_at,
                "custom_excerpt": front_matter.get('description') or front_matter.get('summary', '')
            }

            self.posts.append(post)

            # Process tags - include tags, categories, series, and places
            tags = front_matter.get('tags', [])
            if isinstance(tags, str):
                tags = [tags]

            categories = front_matter.get('categories', [])
            if isinstance(categories, str):
                categories = [categories]

            series = front_matter.get('series', [])
            if isinstance(series, str):
                series = [series]

            places = front_matter.get('places', '')
            if isinstance(places, str) and places:
                places = [places]
            elif not isinstance(places, list):
                places = []

            # Combine all taxonomy fields
            all_tags = tags + categories + series + places

            for tag_name in all_tags:
                if tag_name:
                    tag_id = self.get_tag_id(tag_name)
                    self.posts_tags.append({
                        "tag_id": tag_id,
                        "post_id": post_id
                    })

            print(f"Processed: {file_path.name} -> {title}")

        except Exception as e:
            print(f"Error processing {file_path}: {e}")

    def scan_content_directory(self):
        """Recursively scan content directory for markdown files"""
        for md_file in self.content_dir.rglob("*.md"):
            self.process_markdown_file(md_file)

    def generate_ghost_json(self, output_file: str = "ghost_import.json"):
        """Generate the final Ghost JSON file"""

        # Create users array (single author)
        users = [{
            "id": "1",
            "name": "Sathyajith Bhat",
            "slug": "sathyajith-bhat",
            "email": "sathya@sathyabh.at",
            "profile_image": None,
            "cover_image": None,
            "bio": None,
            "website": "https://sathyabh.at",
            "location": None,
            "accessibility": None,
            "meta_title": None,
            "meta_description": None,
            "created_at": int(time.time() * 1000),
            "updated_at": int(time.time() * 1000)
        }]

        # Create posts_authors relationships
        posts_authors = []
        for post in self.posts:
            posts_authors.append({
                "post_id": post["id"],
                "author_id": "1"
            })

        # Build final JSON structure
        ghost_json = {
            "meta": {
                "exported_on": int(time.time() * 1000),
                "version": "5.0.0"
            },
            "data": {
                "posts": self.posts,
                "tags": list(self.tags.values()),
                "posts_tags": self.posts_tags,
                "users": users,
                "posts_authors": posts_authors
            }
        }

        # Write to file
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(ghost_json, f, indent=2, ensure_ascii=False)

        print(f"\n{'='*60}")
        print(f"Ghost JSON export complete!")
        print(f"{'='*60}")
        print(f"Output file: {output_file}")
        print(f"Total posts: {len(self.posts)}")
        print(f"Total tags: {len(self.tags)}")
        print(f"Total users: {len(users)}")
        print(f"{'='*60}")

def main():
    converter = HugoToGhost(content_dir="content")
    print("Scanning content directory...")
    converter.scan_content_directory()
    print("\nGenerating Ghost JSON...")
    converter.generate_ghost_json()

if __name__ == "__main__":
    main()
