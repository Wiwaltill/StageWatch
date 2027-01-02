// From frontend: node_modules/.bin/esbuild tests/port-move.tsx --bundle --platform=node --loader:.css=empty | node
import React from "react";
import assert from "node:assert/strict";
import { renderToStaticMarkup } from "react-dom/server";
import Switches from "../src/Switches";

const base = { checks: [], options: {}, dependencies: [], results: {} };
const port = { number: 2, link: 1, observedDevice: 3, lag: "LAG 2",
  vlans: [{id: 30, name: "NDI", tagged: true}, {id: 1, tagged: false}] };
const sw = { ...base, id: 1, name: "M4250", lastPorts: {2: "Network Dock"}, results: {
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
  assert.match(tree, /LAG 2.*VLAN 30 · NDI · getaggt.*VLAN 1 · ungetaggt/);
  return tree;
}
assert.doesNotMatch(render(), /Receiver/);
assert.match(render(), /Network Dock.*deckNode.*Deck MK2/);
dock.portObserved = false;
assert.doesNotMatch(render(), /Receiver|Network Dock/);
port.link = 2;
assert.match(render(), /Network Dock.*zuletzt/);
assert.doesNotMatch(render(), /Receiver|deckNode/);
port.link = 1;
dock.portObserved = true;
old.options.autoPort = "0";
assert.match(render(), /Receiver/);
console.log("Portwechsel, fehlende Bestätigung und manuelle Belegung geprüft");
