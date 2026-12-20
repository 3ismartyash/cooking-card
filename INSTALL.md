# Install Cooking Card

Download the named asset from [Releases](https://github.com/3ismartyash/cooking-card/releases/latest). GitHub's **Source code** archives contain the full development project. Use the smaller skill package for installation.

Review the contents before installation. Each skill contains instructions, references, examples, an MIT license and an optional Python validator. Compare the ZIP's SHA-256 with SHA256SUMS.txt using Get-FileHash on Windows or shasum -a 256 on macOS.

## ChatGPT

1. Download **cooking-card-chatgpt.zip**. Keep it zipped.
2. In a workspace with [Skills and uploads enabled](https://help.openai.com/en/articles/20001066-skills-in-chatgpt), open **Skills → Add → Upload from your computer**.
3. Select the file. Wait for the scan and review any warnings. Enable the skill if prompted.
4. Start a new chat in the same workspace. Select Cooking Card and try the check below.

If Skills is missing, check workspace permissions. An ordinary file attachment does not install a skill.

## Claude web or desktop

1. Download **cooking-card.zip**.
2. Open **Plugins → Add → Upload plugin** and select the ZIP. In the older interface use **Customize → Skills → + → Create skill → Upload a skill**.
3. Enable Cooking Card and start a new chat. See [Claude's guide](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

## Codex, Claude Code and OpenCode

1. Extract **cooking-card.zip** once. Find the folder containing SKILL.md.
2. Copy that entire folder to one project location below. Back up an existing copy before replacing it.
3. Restart the assistant in the project. Request Cooking Card by name.

| Assistant | Final location of the instruction file |
| --- | --- |
| Codex | `.agents/skills/cooking-card/SKILL.md` |
| Claude Code | `.claude/skills/cooking-card/SKILL.md` |
| OpenCode | `.opencode/skills/cooking-card/SKILL.md` |

Keep references and scripts beside SKILL.md. If you see cooking-card/cooking-card/SKILL.md, remove one level of nesting. The source repository already includes Codex and Claude Code project copies.

## Check the result

> Use Cooking Card to create an SVG for lemon rice for two. Read the bundled SVG template first. Attach the file and report whether you ran the validator.

Open the file. Check that ingredient rows meet the correct stages, text fits, and no template fields remain. Confirm the skill was selected in the assistant. A generated picture alone does not confirm activation.

For an optional local check, run `python3 scripts/validate_svg.py path/to/card.svg` from the extracted cooking-card folder with Python 3.10 or newer. On Windows use `py` in place of `python3`.

## Other assistants

For Microsoft 365 Copilot, Grok or a chat without Skills, use file attachments only if the service accepts them. Extract the portable package and attach SKILL.md, references/svg-spec.md and references/svg-template.svg. Ask the assistant to follow the instructions for this chat and return SVG text if it cannot attach a file. This is a manual workflow. Native integration and bot hosting are not included.
