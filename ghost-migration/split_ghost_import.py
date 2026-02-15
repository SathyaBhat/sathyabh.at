#!/usr/bin/env python3
"""
Split Ghost import JSON into smaller batches
Useful if the main import file is too large
"""

import json
import time
from pathlib import Path

def split_ghost_import(input_file='ghost_import.json', posts_per_batch=50):
    """Split Ghost import into smaller batches"""

    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    posts = data['data']['posts']
    posts_tags = data['data']['posts_tags']
    posts_authors = data['data']['posts_authors']
    tags = data['data']['tags']
    users = data['data']['users']

    total_posts = len(posts)
    num_batches = (total_posts + posts_per_batch - 1) // posts_per_batch

    print(f"Splitting {total_posts} posts into {num_batches} batches of ~{posts_per_batch} posts each")

    output_dir = Path('ghost_import_batches')
    output_dir.mkdir(exist_ok=True)

    for batch_num in range(num_batches):
        start_idx = batch_num * posts_per_batch
        end_idx = min(start_idx + posts_per_batch, total_posts)

        batch_posts = posts[start_idx:end_idx]
        batch_post_ids = {p['id'] for p in batch_posts}

        # Filter relationships for this batch
        batch_posts_tags = [
            pt for pt in posts_tags
            if pt['post_id'] in batch_post_ids
        ]

        batch_posts_authors = [
            pa for pa in posts_authors
            if pa['post_id'] in batch_post_ids
        ]

        # Get unique tags for this batch
        batch_tag_ids = {pt['tag_id'] for pt in batch_posts_tags}
        batch_tags = [t for t in tags if t['id'] in batch_tag_ids]

        # Create batch JSON
        batch_data = {
            "meta": {
                "exported_on": int(time.time() * 1000),
                "version": "5.0.0"
            },
            "data": {
                "posts": batch_posts,
                "tags": batch_tags,
                "posts_tags": batch_posts_tags,
                "users": users,
                "posts_authors": batch_posts_authors
            }
        }

        # Write batch file
        batch_file = output_dir / f'ghost_import_batch_{batch_num + 1:02d}_of_{num_batches:02d}.json'
        with open(batch_file, 'w', encoding='utf-8') as f:
            json.dump(batch_data, f, indent=2, ensure_ascii=False)

        file_size = batch_file.stat().st_size / 1024 / 1024
        print(f"  Batch {batch_num + 1}/{num_batches}: {len(batch_posts)} posts, "
              f"{len(batch_tags)} tags, {file_size:.2f}MB -> {batch_file.name}")

    print(f"\n✓ Created {num_batches} batch files in {output_dir}/")
    print(f"\nImport them in order:")
    for i in range(num_batches):
        print(f"  {i + 1}. ghost_import_batch_{i + 1:02d}_of_{num_batches:02d}.json")

if __name__ == "__main__":
    import sys

    posts_per_batch = 50
    if len(sys.argv) > 1:
        posts_per_batch = int(sys.argv[1])

    split_ghost_import(posts_per_batch=posts_per_batch)
