// ========================================
// UML CLASS DIAGRAM RENDERER (SVG, no dependencies)
// Input: { classes: [{id, name, kind, attrs, methods, col, row}],
//          relations: [{from, to, kind, label}] }
// Classes sit on a grid; relations are straight lines between boxes with
// the standard UML ends: hollow triangle (inheritance / realization),
// open arrow (association / dependency), diamond (aggregation / composition).
// ========================================

import { escapeHtml } from "./utils.js";

const BOX_W = 210;
const GAP_X = 96;
const GAP_Y = 70;
const PAD = 24;
const LINE = 15;
const HEADER = 34;
const STEREOTYPE = 13;

const STEREOTYPES = {
    interface: "«interface»",
    abstract: "«abstract»",
    event: "«event»",
    module: "«module»",
    library: "«library»"
};

const DASHED = new Set(["implements", "dependency"]);

function boxHeight(item) {
    const header = HEADER + (STEREOTYPES[item.kind] ? STEREOTYPE : 0);
    const section = lines => (lines.length ? lines.length * LINE + 10 : 10);
    return header + section(item.attrs) + section(item.methods);
}

function layout(classes) {
    const rowHeights = [];
    classes.forEach(item => {
        rowHeights[item.row] = Math.max(rowHeights[item.row] || 0, boxHeight(item));
    });
    const rowTop = [];
    let y = PAD;
    for (let row = 0; row < rowHeights.length; row++) {
        rowTop[row] = y;
        y += (rowHeights[row] || 0) + GAP_Y;
    }
    const columns = Math.max(...classes.map(item => item.col)) + 1;
    const boxes = new Map(classes.map(item => {
        const h = boxHeight(item);
        // Vertically centre a box inside its row.
        const top = rowTop[item.row] + ((rowHeights[item.row] - h) / 2);
        return [item.id, { ...item, x: PAD + item.col * (BOX_W + GAP_X), y: top, w: BOX_W, h }];
    }));
    return { boxes, width: PAD * 2 + columns * BOX_W + (columns - 1) * GAP_X, height: y - GAP_Y + PAD };
}

function renderBox(box) {
    const stereotype = STEREOTYPES[box.kind];
    let y = box.y;
    const parts = [
        `<g class="uml-class uml-${box.kind}">`,
        `<rect x="${box.x}" y="${box.y}" width="${box.w}" height="${box.h}" rx="2"/>`
    ];
    if (stereotype) {
        parts.push(`<text class="uml-stereotype" x="${box.x + box.w / 2}" y="${y + 16}">${stereotype}</text>`);
        y += STEREOTYPE;
    }
    const nameClass = box.kind === "abstract" ? "uml-name uml-italic" : "uml-name";
    parts.push(`<text class="${nameClass}" x="${box.x + box.w / 2}" y="${y + 22}">${escapeHtml(box.name)}</text>`);
    y += HEADER;

    for (const lines of [box.attrs, box.methods]) {
        parts.push(`<line class="uml-divider" x1="${box.x}" x2="${box.x + box.w}" y1="${y - 4}" y2="${y - 4}"/>`);
        lines.forEach((line, index) => {
            parts.push(`<text class="uml-member" x="${box.x + 10}" y="${y + 9 + index * LINE}">${escapeHtml(line)}</text>`);
        });
        y += (lines.length ? lines.length * LINE + 10 : 10);
    }
    parts.push("</g>");
    return parts.join("");
}

// Point where the segment from the box centre towards (dx, dy) leaves the box.
function edgePoint(box, dx, dy) {
    const cx = box.x + box.w / 2;
    const cy = box.y + box.h / 2;
    const scale = Math.min(
        dx ? (box.w / 2) / Math.abs(dx) : Infinity,
        dy ? (box.h / 2) / Math.abs(dy) : Infinity
    );
    return [cx + dx * scale, cy + dy * scale];
}

function renderRelation(relation, boxes) {
    const from = boxes.get(relation.from);
    const to = boxes.get(relation.to);
    if (!from || !to) return "";
    const dx = (to.x + to.w / 2) - (from.x + from.w / 2);
    const dy = (to.y + to.h / 2) - (from.y + from.h / 2);
    const [x1, y1] = edgePoint(from, dx, dy);
    const [x2, y2] = edgePoint(to, -dx, -dy);

    const kind = relation.kind;
    const end = { inherits: "triangle", implements: "triangle", association: "arrow", dependency: "arrow" }[kind];
    const start = { aggregation: "diamond", composition: "diamond-filled" }[kind];
    const attrs = [
        `class="uml-relation uml-${kind}"`,
        `x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}"`,
        DASHED.has(kind) ? 'stroke-dasharray="6 4"' : "",
        end ? `marker-end="url(#uml-${end})"` : "",
        start ? `marker-start="url(#uml-${start})"` : ""
    ].join(" ");

    let label = "";
    if (relation.label) {
        // Labels sit next to the line (above a horizontal one, to the right
        // of a vertical one) so they never hide the line ends.
        const mx = (x1 + x2) / 2;
        const my = (y1 + y2) / 2;
        const horizontal = Math.abs(x2 - x1) >= Math.abs(y2 - y1);
        const [lx, ly, anchor] = horizontal ? [mx, my - 7, "middle"] : [mx + 7, my + 3, "start"];
        label = `<text class="uml-label" x="${lx}" y="${ly}" text-anchor="${anchor}">${escapeHtml(relation.label)}</text>`;
    }
    return `<line ${attrs}/>${label}`;
}

const MARKERS = `
    <defs>
        <marker id="uml-triangle" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="12" markerHeight="12" orient="auto-start-reverse" markerUnits="userSpaceOnUse">
            <path d="M1,1 L11,6 L1,11 Z" class="uml-marker-hollow"/>
        </marker>
        <marker id="uml-arrow" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="11" markerHeight="11" orient="auto-start-reverse" markerUnits="userSpaceOnUse">
            <path d="M1,1 L11,6 L1,11" class="uml-marker-open"/>
        </marker>
        <marker id="uml-diamond" viewBox="0 0 16 10" refX="1" refY="5" markerWidth="16" markerHeight="10" orient="auto" markerUnits="userSpaceOnUse">
            <path d="M1,5 L8,1 L15,5 L8,9 Z" class="uml-marker-hollow"/>
        </marker>
        <marker id="uml-diamond-filled" viewBox="0 0 16 10" refX="1" refY="5" markerWidth="16" markerHeight="10" orient="auto" markerUnits="userSpaceOnUse">
            <path d="M1,5 L8,1 L15,5 L8,9 Z" class="uml-marker-filled"/>
        </marker>
    </defs>`;

export function renderUml(diagram, title = "UML") {
    const { boxes, width, height } = layout(diagram.classes);
    const names = diagram.classes.map(item => item.name).join(", ");
    return `
        <svg class="uml" viewBox="0 0 ${width} ${height}" width="${width}" height="${height}"
             role="img" aria-label="${escapeHtml(`${title}: диаграмма классов (${names})`)}"
             xmlns="http://www.w3.org/2000/svg">
            ${MARKERS}
            ${diagram.relations.map(relation => renderRelation(relation, boxes)).join("")}
            ${[...boxes.values()].map(renderBox).join("")}
        </svg>`;
}

export const UML_LEGEND = `
    <ul class="uml-legend" aria-label="Обозначения">
        <li><svg width="44" height="12"><line x1="2" y1="6" x2="32" y2="6"/><path d="M32,1 L42,6 L32,11 Z" class="hollow"/></svg> наследование</li>
        <li><svg width="44" height="12"><line x1="2" y1="6" x2="32" y2="6" stroke-dasharray="5 3"/><path d="M32,1 L42,6 L32,11 Z" class="hollow"/></svg> реализация</li>
        <li><svg width="44" height="12"><line x1="2" y1="6" x2="40" y2="6"/><path d="M32,1 L42,6 L32,11" class="open"/></svg> ассоциация</li>
        <li><svg width="44" height="12"><line x1="2" y1="6" x2="40" y2="6" stroke-dasharray="5 3"/><path d="M32,1 L42,6 L32,11" class="open"/></svg> зависимость</li>
        <li><svg width="44" height="12"><path d="M2,6 L9,2 L16,6 L9,10 Z" class="hollow"/><line x1="16" y1="6" x2="42" y2="6"/></svg> агрегация</li>
    </ul>`;
