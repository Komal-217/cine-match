// Small tools that every other file uses.


// ---------- 1. Settings ----------

// Where the backend is.
// - On your computer the website runs on port 5500 and the backend on 8000.
// - Online (Vercel) both share one address, so "" means "this same site".
const RUNNING_LOCALLY = location.port === "5500";
const API_URL = RUNNING_LOCALLY ? "http://127.0.0.1:8000" : "";
const API_TIMEOUT = 45000;   // milliseconds; longer than the backend's worst case (38s)
const IMAGE_URL = "https://image.tmdb.org/t/p";


// ---------- 2. Creating elements ----------

// element("p", "tagline", "Hello") makes <p class="tagline">Hello</p>.
// textContent treats the text as plain text, never as HTML. That matters:
// reviews are written by strangers and could contain <script> ("XSS" attack).
function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

// A picture, or a box with some text when there is no picture.
function picture(path, size, alt, fallbackText) {
  if (!path) return element("div", "poster no-image", fallbackText);

  const img = element("img", "poster");
  img.loading = "lazy";   // only download it when it is about to be visible
  img.alt = alt;
  img.src = `${IMAGE_URL}/${size}${path}`;
  return img;
}

// A <section> with a heading.
function section(title, className) {
  const node = element("section", className);
  node.append(element("h2", "", title));
  return node;
}

// A clickable title for lists.
// style: "result" (story next to the poster) or "tile" (poster on top)
function titleCard(card, style) {
  const link = element("a", style);
  link.href = `#${card.kind}/${card.id}`;

  const year = card.date ? card.date.slice(0, 4) : "Year unknown";
  const rating = card.rating ? `rated ${card.rating.toFixed(1)}` : "not rated yet";

  const text = element("div", "card-text");
  text.append(
    element("h3", "", card.title),
    element("p", "facts", `${card.label}, ${year}, ${rating}`),
  );
  if (style === "result") {
    text.append(element("p", "overview", card.overview || "No description available."));
  }

  // alt is "" because the title is right next to the poster.
  link.append(picture(card.poster_path, "w342", "", "No poster"), text);
  return link;
}

function cardList(cards, style) {
  const list = element("ul", `${style}s`);
  for (const card of cards) {
    const item = element("li");
    item.append(titleCard(card, style));
    list.append(item);
  }
  return list;
}


// ---------- 3. Formatting ----------

// 169 -> "2h 49m"
function formatRuntime(minutes) {
  if (!minutes) return "Not available";
  if (minutes < 60) return `${minutes}m`;
  return `${Math.floor(minutes / 60)}h ${minutes % 60}m`;
}

// "2014-11-05" -> "5 November 2014"
function formatDate(date) {
  if (!date) return "Not available";
  return new Date(`${date}T00:00:00`).toLocaleDateString("en-GB", {
    day: "numeric", month: "long", year: "numeric",
  });
}

// plural(1, "season") -> "1 season", plural(5, "season") -> "5 seasons"
function plural(count, word) {
  return `${count.toLocaleString("en")} ${word}${count === 1 ? "" : "s"}`;
}


// ---------- 4. The robot ----------

const robot = document.getElementById("robot");
const message = document.getElementById("message");
const spoken = document.getElementById("message-spoken");

// Make text appear letter by letter, as if a robot is writing it.
// The whole text is in the page from the start; the part that is not "typed"
// yet is only invisible. So nothing jumps around while it types.
const typingTimers = new Map();

function typeText(node, text, lettersPerSecond = 45) {
  clearInterval(typingTimers.get(node));   // stop an older text in the same place

  // Some people turn motion off in their computer's settings. Respect that.
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    node.classList.remove("typing");
    node.textContent = text;
    return;
  }

  const typed = element("span", "typed");
  const waiting = element("span", "waiting", text);
  node.replaceChildren(typed, waiting);
  node.classList.add("typing");

  const start = performance.now();
  const timer = setInterval(() => {
    const seconds = (performance.now() - start) / 1000;
    const count = Math.ceil(seconds * lettersPerSecond);
    typed.textContent = text.slice(0, count);
    waiting.textContent = text.slice(count);

    if (count >= text.length || !node.isConnected) {
      clearInterval(timer);
      typingTimers.delete(node);
      node.classList.remove("typing");
    }
  }, 30);
  typingTimers.set(node, timer);
}

// Change the robot's face and what it says.
function setRobot(state, text) {
  robot.dataset.state = state;
  spoken.textContent = text;
  typeText(message, text);
}


// ---------- 5. Talking to the backend ----------

// "async" = this function has to wait for something.
// "await" = pause here until it is ready, without freezing the page.
async function askBackend(path, options = {}) {
  let response;
  try {
    response = await fetch(API_URL + path, { ...options, signal: AbortSignal.timeout(API_TIMEOUT) });
  } catch (error) {
    // fetch only throws when there was no answer at all.
    if (error.name === "TimeoutError") {
      throw new Error("The request took too long. Try again in a moment.");
    }
    throw new Error("I cannot reach the CineMatch backend. Check that uvicorn is running.");
  }

  // Answers like 404 or 503 do NOT throw, so we check for them ourselves.
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const reason = typeof body.detail === "string" ? body.detail : `Error ${response.status}.`;
    throw new Error(reason);   // the message written in backend/api.py
  }
  return response.json();
}

// The same, but remembers answers, so going Back is instant.
const cache = new Map();

async function getJson(path) {
  if (!cache.has(path)) cache.set(path, await askBackend(path));
  return cache.get(path);
}
