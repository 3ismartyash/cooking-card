# Cooking Card maintenance

Edit skills/cooking-card/SKILL.md and references there. Edit the validator in scripts/validate_svg.py and the license at the repository root. Run the following commands from the repository root with Python 3.10 or newer.

1. `python3 scripts/sync_skills.py` copies the validator and license into the skill and refreshes .agents, .claude and assets/examples. Do not edit those copies directly.
2. `python3 scripts/sync_skills.py --check`
3. `python3 scripts/validate_svg.py --all`
4. `python3 -m unittest discover -s tests -v`
5. `python3 scripts/release.py` builds and checks the release assets in dist.
6. `git diff --check`

For installation, follow [INSTALL.md](INSTALL.md). Copy only the selected skill folder. Avoid overwriting local changes. Use the sample request to check activation.

For publication, tag the verified commit with the version in plugin.json prefixed with v. Attach the three named ZIPs, INSTALL.md and SHA256SUMS.txt from dist. Verify the published hashes.
