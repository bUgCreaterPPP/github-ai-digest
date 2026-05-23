"""GitHub AI Daily Digest — orchestrator."""

import os
import sys

from dotenv import load_dotenv

from github_client import fetch_top_repos, fetch_readme
from summarizer import generate_digest
from email_sender import send_digest

load_dotenv()


def main():
    # Validate required env vars
    missing = []
    for var in ("ANTHROPIC_API_KEY", "QQ_EMAIL", "QQ_SMTP_AUTH_CODE"):
        if not os.getenv(var):
            missing.append(var)
    if missing:
        print(f"Missing environment variables: {', '.join(missing)}")
        print("Copy .env.example to .env and fill in the values.")
        sys.exit(1)

    print("Searching GitHub for trending AI repos...")
    repos = fetch_top_repos(top_n=10)
    if not repos:
        print("No repos found. Exiting.")
        sys.exit(1)

    print(f"Found {len(repos)} repos. Fetching READMEs...")
    repos_with_readmes = []
    for repo in repos:
        name = repo["full_name"]
        stars = repo.get("stargazers_count", 0)
        heat = repo.get("_heat", 0)
        source = repo.get("_source", "?")
        print(f"  - [{source}] {name} (stars={stars}, heat={heat:.1f})")
        readme = fetch_readme(name)
        repos_with_readmes.append((repo, readme))

    print("Generating digest with Claude...")
    digest = generate_digest(repos_with_readmes)

    print("Sending email...")
    send_digest(digest)

    print("Done! Digest sent.")
    print(digest)


if __name__ == "__main__":
    main()
