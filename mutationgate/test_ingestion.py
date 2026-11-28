"""Test script for repository ingestion."""

import sys
sys.path.insert(0, '.')

from mutationgate.ingestion import RepositoryIngestor, CandidateTask
import json


def test_local_repo():
    """Test with a local repository if available."""
    # Look for any Python repo in common locations
    import os
    test_paths = [
        "/tmp/test_repo",
        os.path.expanduser("~/test_repo"),
    ]

    for path in test_paths:
        if os.path.exists(path):
            print(f"Found test repo at {path}")
            return path

    return None


def test_with_clone():
    """Test by cloning a small known repository."""
    ingestor = RepositoryIngestor()

    # Use a small, well-known Python repo for testing
    test_repos = [
        "https://github.com/psf/requests",  # Too large
        "https://github.com/pallets/click",  # Medium
    ]

    for repo_url in test_repos:
        try:
            print(f"Cloning {repo_url}...")
            metadata = ingestor.ingest_repository(repo_url, is_remote=True)
            print(f"Success! Analyzed {metadata.name}")
            print(f"Python files: {len(metadata.python_files)}")
            print(f"Test files: {len(metadata.test_files)}")
            print(f"Modules: {len(metadata.modules)}")
            print(f"Functions: {len(metadata.functions)}")
            print(f"Classes: {len(metadata.classes)}")

            candidates = ingestor.extract_candidate_tasks(metadata)
            print(f"\nExtracted {len(candidates)} candidate tasks:")
            for c in candidates[:5]:
                print(f"  - {c.title} ({c.task_type}, {c.complexity_estimate})")

            # Save output
            output = {
                "metadata": {
                    "name": metadata.name,
                    "path": metadata.path,
                    "python_files": metadata.python_files[:20],  # Truncate
                    "test_files": metadata.test_files,
                    "modules": metadata.modules,
                    "functions": metadata.functions[:20],
                    "classes": metadata.classes
                },
                "candidates": [
                    {
                        "id": c.id,
                        "title": c.title,
                        "description": c.description,
                        "task_type": c.task_type,
                        "complexity_estimate": c.complexity_estimate,
                        "files_involved": c.files_involved,
                        "acceptance_criteria": c.acceptance_criteria
                    }
                    for c in candidates
                ]
            }

            with open("test_ingestion_output.json", "w") as f:
                json.dump(output, f, indent=2)

            print("\nOutput saved to test_ingestion_output.json")
            return True

        except Exception as e:
            print(f"Failed to clone {repo_url}: {e}")
            continue

    return False


if __name__ == "__main__":
    # Try local first
    local = test_local_repo()
    if local:
        ingestor = RepositoryIngestor()
        metadata = ingestor.ingest_repository(local)
        candidates = ingestor.extract_candidate_tasks(metadata)
        print(f"Local repo: {len(candidates)} candidates")
    else:
        print("No local test repo found, trying remote clone...")
        test_with_clone()