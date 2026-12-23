// KH: every button that shows only an icon has a name for screen readers, in Mealie's templates as well as in ours.
import { readdirSync, readFileSync } from "node:fs";
import { parse } from "vue/compiler-sfc";
import { expect, test } from "vitest";

// the parts of Vue's template tree this test reads
interface TemplateNode {
  type: number;
  tag?: string;
  content?: unknown;
  props?: { type: number; name: string; arg?: { content?: string } }[];
  children?: TemplateNode[];
  loc: { start: { line: number } };
}
const ELEMENT = 1, TEXT = 2, INTERPOLATION = 5, ATTRIBUTE = 6;
const NAMES = ["aria-label", "title", "text"];
const SILENT = ["v-icon", "v-tooltip", "v-progress-circular"]; // a tooltip shows on hover only and names nothing

const named = (node: TemplateNode) => node.props!.some(prop =>
  NAMES.includes(prop.type === ATTRIBUTE ? prop.name : prop.name === "bind" ? prop.arg?.content ?? "" : ""));

/** Whether something inside NODE can be read out; what fills a slot is not known here and counts as readable, a text
 * that is left out on a small screen ({{ xs ? null : name }}) does not. */
function readable(node: TemplateNode): boolean {
  if (node.type === TEXT) return !!String(node.content).trim();
  if (node.type === INTERPOLATION) return !/[?:]\s*(?:null|undefined|""|'')/.test((node.content as { content: string }).content);
  if (node.type !== ELEMENT) return false;
  if (SILENT.includes(node.tag!)) return false;
  return node.tag === "slot" || named(node) || node.children!.some(readable);
}

/** The lines of FILE with a button nobody can read out. */
function unnamed(file: string): string[] {
  const found: string[] = [];
  const visit = (node: TemplateNode) => {
    if (["v-btn", "v-fab", "button"].includes(node.tag ?? "") && !named(node) && !node.children!.some(readable)) {
      found.push(`${file}:${node.loc.start.line}`);
    }
    node.children?.forEach(visit);
  };
  const template = parse(readFileSync(file, "utf8")).descriptor.template;
  if (template?.ast) visit(template.ast as unknown as TemplateNode);
  return found;
}

test("no icon button without a name", () => {
  const files = ["app", "kh/app"].flatMap(root => readdirSync(root, { recursive: true, encoding: "utf8" })
    .filter(name => name.endsWith(".vue")).map(name => `${root}/${name}`));
  expect(files.length).toBeGreaterThan(200);
  expect(files.flatMap(unnamed)).toEqual([]);
});
