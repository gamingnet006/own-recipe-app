// KH: the small collection of drawings for cooking steps (D120), drawn for Kochheft. Each has an SVG file in
// frontend/kh/public/kh-steps, its name and tip in kh/lang, and the words of a step it fits. Files never change their
// name: saved recipes point to them.
import { DRAWING_FOLDER, splitPictures } from "./step-pictures";

/** WORDS: German and English recipe words, compared without any AI; [^.] keeps a pattern within one sentence. */
export const DRAWINGS: { key: string; words: RegExp }[] = [
  { key: "fold-in", words: /unter(?:zu|ge)?h[eo]b|unterzieh|\bfold\w*\b[^.]{0,40}\bin(?:to)?\b/i },
  { key: "water-bath", words: /wasserbad|bain[- ]marie|water bath|double boiler/i },
  { key: "toothpick-test", words: /stäbchenprobe|garprobe|holzstäbchen|zahnstocher|toothpick/i },
  { key: "dice-onion", words: /(?:zwiebel|schalotte)[^.]*(?:würf|hack|schneid)|(?:dice|chop|cut)\w*\b[^.]*(?:onion|shallot)|(?:onion|shallot)s?\b[^.]*\b(?:dice|chop|cut)/i },
  { key: "separate-eggs", words: /\beier\b[^.]{0,30}trennen|\bseparate\b[^.]{0,30}\b(?:eggs?|yolks?)\b/i },
  { key: "stiff-peaks", words: /\bsteif|\bstiff\b|\bpeaks\b/i },
  { key: "knead", words: /knet|\bknead/i },
  { key: "let-rise", words: /\bgehen lassen|\baufgehen|\b(?:rise|prove)\b/i },
  { key: "roll-out", words: /ausroll|ausgerollt|\broll\w*\b[^.]{0,60}\b(?:aus|out)\b/i },
  { key: "roll-up", words: /(?:auf|ein|zusammen)(?:ge)?roll|\broll\w*\b[^.]{0,60}\bup\b/i },
  { key: "braid", words: /flecht|geflochten|\bbraid|\bplait/i },
  { key: "grease-tin", words: /(?:ein|aus)?(?:ge)?fette[nt]|\bgreas(?:e|ed|ing)\b/i },
  { key: "fill-cups", words: /(?:förmchen|mulden|muffin|cupcake)[^.]*(?:füll|verteil)|(?:füll|verteil|\bdivide|\bfill|\bspoon)[^.]*(?:förmchen|mulden|muffin|cupcake)/i },
  { key: "piping-bag", words: /spritzbeutel|spritztülle|aufspritzen|\bpip(?:e|ing)\b/i },
  { key: "sift", words: /(?:mehl|puderzucker|kakao|backpulver|stärke)\b[^.]*\bsieb(?:en)?\b|(?:durch|hinein|ge)sieb|\bsift/i },
  { key: "drain", words: /abgie(?:ß|ss)|abgegossen|abtropf|\bdrain/i },
  { key: "sear", words: /anbrat|angebraten|\bsear\b/i },
  { key: "simmer", words: /köchel|\bsimmer/i },
  { key: "blend", words: /pürier|stabmixer|\bblend|\bpur[eé]e/i },
  { key: "bread-coat", words: /panier(?!mehl)|\bcoat\w*\b[^.]{0,60}crumbs|\bdredge/i },
  { key: "layer", words: /schicht|\blayer/i },
  { key: "brush", words: /bestr(?:ei|i)ch|bepinsel|einpinsel|\bbrush/i },
  { key: "middle-rack", words: /mittler\w*\s+(?:schiene|einschub)|\b(?:middle|cent(?:er|re))\s+(?:rack|shelf|of the oven)/i },
  { key: "chill", words: /(?:kalt|kühl)\s?(?:ge)?stell|kühlschrank|\bchill|\bfridge|\brefrigerat/i },
];

/** The address of the drawing KEY. */
export const drawingSource = (key: string) => `${DRAWING_FOLDER}${key}.svg`;

/** The drawings that fit the words of a step's TEXT, in the order of the collection. */
export function suggestedDrawings(text: string): string[] {
  const { words } = splitPictures(text);
  return DRAWINGS.filter(drawing => drawing.words.test(words)).map(drawing => drawing.key);
}

/** The picture tag of the drawing KEY with its NAME and TIP, which stay in the language of whoever adds it. */
export const drawingTag = (key: string, name: string, tip: string) => `<img src="${drawingSource(key)}" alt="${name}" title="${tip}"/>`;
