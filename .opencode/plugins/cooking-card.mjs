// OpenCode V1 uses server(); V2 uses setup().
// Both register the on-demand cooking-card skill and /cooking-card command
// without always-on system prompt injection.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const skillsDir = path.resolve(__dirname, '../../skills');
const skillPath = path.join(skillsDir, 'cooking-card', 'SKILL.md');
const commandPath = path.join(__dirname, '..', 'command', 'cooking-card.md');

const SKILL_ID = 'cooking-card';
const FALLBACK_DESCRIPTION =
  'Generates a beginner-friendly, left-to-right tabular cooking card as a ' +
  'standalone pure-SVG diagram from a dish name, fridge ingredients, recipe, ' +
  'URL, or modification request.';

async function commandDefinition() {
  const raw = await fs.promises.readFile(commandPath, 'utf8');
  const match = raw.match(
    /^---[^\S\r\n]*\r?\n([\s\S]*?)\r?\n---[^\S\r\n]*(?:\r?\n|$)([\s\S]*)$/,
  );
  if (!match) {
    throw new Error(`Missing command frontmatter in ${commandPath}`);
  }
  return { ...JSON.parse(match[1]), template: match[2].trim() };
}

function skillBody() {
  return fs
    .readFileSync(skillPath, 'utf8')
    .replace(/^---[^\S\r\n]*\r?\n[\s\S]*?\r?\n---[^\S\r\n]*(?:\r?\n|$)/, '')
    .trim();
}

export default {
  id: SKILL_ID,

  async setup(ctx) {
    try {
      const content = skillBody();
      await ctx.skill.transform((editor) => {
        if (editor.get(SKILL_ID)) return;
        editor.add({
          id: SKILL_ID,
          name: SKILL_ID,
          description: FALLBACK_DESCRIPTION,
          path: skillPath,
          content,
        });
      });
    } catch {
      // Keep the /cooking-card command available if skill registration fails.
    }

    try {
      const command = await commandDefinition();
      await ctx.command.transform((editor) => {
        if (editor.get(SKILL_ID)) return;
        editor.add({
          id: SKILL_ID,
          name: SKILL_ID,
          ...command,
        });
      });
    } catch {
      // Keep skill registration intact if command loading fails.
    }
  },

  async server() {
    return {
      config: async (config) => {
        if (!config.skills) config.skills = {};
        if (!Array.isArray(config.skills.paths)) config.skills.paths = [];
        if (!config.skills.paths.includes(skillsDir)) {
          config.skills.paths.push(skillsDir);
        }

        if (!config.command) config.command = {};
        if (!config.command[SKILL_ID]) {
          config.command[SKILL_ID] = await commandDefinition();
        }
      },
    };
  },
};
