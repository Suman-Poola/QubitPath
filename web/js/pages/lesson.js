import { h, mount } from "../ui.js";

export function render(root) {
  mount(root, h("div", { class: "qp-narrow qp-panel" }, h("h1", {}, "Coming soon"), h("p", {}, "This page is being rebuilt.")));
}
