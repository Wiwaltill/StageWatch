// From frontend: node_modules/.bin/esbuild tests/port-move.tsx --bundle --platform=node --loader:.css=empty | node
import React from "react";
import assert from "node:assert/strict";
import { renderToStaticMarkup } from "react-dom/server";
import Switches from "../src/Switches";

const base = { checks: [], options: {}, dependencies: [], results: {} };
const port = { number: 2, link: 1, observedDevice: 3, lag: "LAG 2",
  vlans: [{id: 30, name: "NDI", tagged: true}, {id: 1, name: "default", tagged: false}] };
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
  assert.match(tree.replace(/<[^>]+>/g, ""), /LAG 2.*30 · NDI · T.*1 · Default · U/);
  assert.doesNotMatch(tree, /VLAN |getaggt/);
  assert.match(tree, /data-vlan="30" data-tagged="true"/);
  assert.match(tree, /data-vlan="1" data-tagged="false"/);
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

function uplink(id: number, peer: number) {
  const name = "M4250 " + id;
  const peerName = "M4250 " + peer;
  const link = { ...port, number: 1, peerName, peerPort: 1, peer: peerName + " · Port 1" };
  return { ...base, id, name, results: { M4250: { metrics: { name, ports: [link] } } } };
}
const pair = [uplink(1, 2), uplink(2, 1)];
const view = () => renderToStaticMarkup(<Switches p={{id: 1}} ds={pair} />);
const topology = view().split('class="switchGrid"')[0];
assert.equal(topology.match(/Auto LAG/g)?.length, 2);
assert.doesNotMatch(topology, /data-vlan|LAG 2/);
assert.match(view().split('class="switchGrid"')[1], /data-vlan="30"/);
pair[1].results.M4250.metrics.ports[0].peerPort = 4;
assert.doesNotMatch(view(), /Auto LAG/);
