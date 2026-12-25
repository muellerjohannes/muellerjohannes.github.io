// Markdown stays readable on its own. Enhance existing lists without fetching data.
const main = document.querySelector("main");
const back = document.querySelector("#return");

for (const item of main.querySelectorAll("#home li, #activities li, #cv li, #courses + ul li")) {
  const body = item.querySelector("p") || item;
  const first = body.firstChild;
  const match = first?.nodeValue?.match(/^([^:\n]{0,22}\d{4}):\s+/);
  if (!match) continue;
  const date = document.createElement("span");
  date.className = "date";
  date.textContent = match[1].replace(/(\d{4})-(\d{4})/, "$1–$2");
  first.deleteData(0, match[0].length);
  const description = document.createElement("div");
  description.append(...body.childNodes);
  item.replaceChildren(date, description);
  item.classList.add("dated");
}

// Present each supervised project with its title first, like a paper.
for (const item of main.querySelectorAll("#teaching h3 + ul li")) {
  const title = item.querySelector("em");
  if (!title) continue;
  const before = title.previousSibling?.nodeValue;
  const after = title.nextSibling?.nodeValue;
  if (!before || !after) continue;
  const byline = document.createElement("div");
  byline.className = "byline";
  byline.textContent = before.trim().replace(/,\s*$/, "").replace(", ", " · ");
  const position = document.createElement("div");
  position.className = "venue";
  position.textContent = after.replace(/^, Next position: /, "Next position · ");
  item.replaceChildren(title, byline, position);
}

// Each category is a regular section link when scripting is unavailable.
const links = [...main.querySelectorAll("#categories a")];
if (links.length) {
  function showCategory() {
    const current = links.find(link => link.hash === location.hash) || links[0];
    for (const link of links) {
      if (link === current) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    }
    let active = true;
    for (const child of main.children) {
      if (child.tagName === "H2") {
        active = current.hash === "#" + child.id;
        child.hidden = true;
      } else if (child.tagName !== "NAV") {
        child.hidden = !active;
      }
    }
    document.title = current.textContent + " — Activities — " + document.querySelector("h1").textContent;
  }
  showCategory();
  for (const link of links) {
    link.addEventListener("click", event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
      event.preventDefault();
      if (link.hash !== location.hash) history.pushState(null, "", link.hash);
      showCategory();
      window.scrollTo(0, 0);
    });
  }
  window.addEventListener("hashchange", showCategory);
  window.addEventListener("popstate", showCategory);
  back.addEventListener("click", event => {
    event.preventDefault();
    document.querySelector("h1 a").focus();
    window.scrollTo(0, 0);
  });
}

function updateReturn() {
  back.hidden = main.getBoundingClientRect().bottom + scrollY <= innerHeight - 24;
}
updateReturn();
window.addEventListener("resize", updateReturn);
if ("ResizeObserver" in window) new ResizeObserver(updateReturn).observe(main);
