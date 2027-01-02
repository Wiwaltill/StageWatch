// From frontend: node_modules/.bin/esbuild tests/port-move.tsx --bundle --platform=node --loader:.css=empty | node
import React from "react";
import assert from "node:assert/strict";
import { renderToStaticMarkup } from "react-dom/server";
import Switches from "../src/Switches";

const base = { checks: [], options: {}, dependencies: [], results: {} };
const port = { number: 2, link: 1, observedDevice: 3 };
const sw = { ...base, id: 1, name: "M4250", results: {
  M4250: { metrics: { ports: [{number: 1}, port] } },
}};
const atPort = { ...base, switch: 1, switch_port: "2", options: { autoPort: "1" } };
const old = { ...atPort, id: 2, name: "Receiver", kind: "Netzwerkgerät" };
const dock = { ...atPort, id: 3, name: "Network Dock", portObserved: true,
  instance: "streamdeck:dock", checks: ["Oberfläche"] };
const deck = { ...base, id: 4, name: "Deck MK2", instance: "streamdeck:mk2",
  checks: ["Oberfläche"], dependencies: [3] };

function render() {
  const html = renderToStaticMarkup(<Switches p={{id: 1}} ds={[sw, old, dock, deck]} />);
  const tree = html.split("</article>")[0];
  assert.match(tree, /Network Dock.*deckNode.*Deck MK2/);
  return tree;
}
assert.doesNotMatch(render(), /Receiver/);
dock.portObserved = false;
assert.match(render(), /Receiver/);
dock.portObserved = true;
old.options.autoPort = "0";
assert.match(render(), /Receiver/);
console.log("Portwechsel, fehlende Bestätigung und manuelle Belegung geprüft");
