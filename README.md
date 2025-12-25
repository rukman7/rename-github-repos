# GitHub Repository Renamer

This script renames all repositories in a GitHub user or organization to a clean naming convention:
- lowercase
- hyphen separated
- no spaces / underscores / dots
- no special characters

Example conversions:
My Repository -> my-repository
network_Automation -> network-automation
Terraform.AWS.VPC -> terraform-aws-vpc

## Requirements
- Python 3.8+
- GitHub Personal Access Token with repo (or org equivalent) permissions

## Setup
Save the script as rename_github_repos.py

Export your token:
export GITHUB_TOKEN=YOUR_TOKEN

## Usage

Dry run (recommended first)
User:
./rename_github_repos.py --owner-type user --owner YOUR_USERNAME

Organization:
./rename_github_repos.py --owner-type org --owner YOUR_ORG

Apply changes
User:
./rename_github_repos.py --owner-type user --owner YOUR_USERNAME --apply

Organization:
./rename_github_repos.py --owner-type org --owner YOUR_ORG --apply

## Optional
Include archived repos:
--include-archived

Provide token explicitly:
--token YOUR_TOKEN

## Notes
- Dry-run by default
- Archived repos skipped unless included
- Skips if target name already exists
- GitHub auto-redirects renamed repos, but update CI / docs if required

