# Cooking Card

Turn a dish name, ingredients, pasted recipe or recipe URL into a PNG cooking card you can save to your phone. Read from left to right. Each cooking step spans the ingredients it uses.

**[Download the skill](https://github.com/3ismartyash/cooking-card/releases/latest/download/cooking-card.zip)** · [ChatGPT package](https://github.com/3ismartyash/cooking-card/releases/latest/download/cooking-card-chatgpt.zip) · [Installation guide](INSTALL.md) · [Example cards](https://github.com/3ismartyash/cooking-card/releases/latest/download/cooking-card-examples.zip)

## Try it

1. Download the package for your assistant. Keep it zipped for a web upload.
2. Follow the [setup steps](INSTALL.md) for your platform.
3. Start a new conversation and ask the following.

> Use Cooking Card to make Chennai-style lemon rice for two. Include the preparation time, heat settings and a visual cue for each step.

Save the PNG and open it in your phone's gallery. You can zoom in or print in landscape orientation.

## What's new in 1.1.0

Cooking Card builds and validates its SVG layout, then exports a high-resolution PNG for download. You can still request the SVG. PNG delivery requires an assistant that can render SVG and attach files.

## Example cards

### Rajma masala · overnight preparation
![Rajma masala in three connected columns](assets/examples/rajma-masala.svg)

### Garlic butter pasta · four columns
![Garlic butter pasta](assets/examples/garlic-butter-pasta.svg)

### Brownies · five columns
![Classic brownies](assets/examples/classic-brownies.svg)

## Compatibility

The release includes a portable skill folder, an adapted ChatGPT upload and example SVGs. Availability depends on your account and workspace. Automated checks cover file structure and SVG rules. Live installation on each service is unverified.

See [build instructions](AGENTS.md), [security guidance](SECURITY.md) and the [MIT license](LICENSE).

Copyright © 2026 3ismartyash and cooking-card contributors.
