(() => {
  const base = window.SITE_BASE || "/";
  const workList = document.querySelector("#work-list");
  if (!workList && !document.querySelector("#detail-page")) return;

  const safeUrl = (value) => {
    if (!value) return "";
    try {
      const url = new URL(value, window.location.origin);
      return ["https:", "http:"].includes(url.protocol) ? url.href : "";
    } catch {
      return "";
    }
  };
  const element = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const link = (href, text, className = "") => {
    const node = element("a", className, text);
    node.href = href;
    if (/^https?:\/\//i.test(href)) {
      node.target = "_blank";
      node.rel = "noopener noreferrer";
    }
    return node;
  };
  const tags = (values) => {
    const list = element("div", "tag-list");
    (values || []).forEach((value) => list.append(element("span", "tag", value)));
    return list;
  };
  const getEmbed = (value) => {
    try {
      const url = new URL(value);
      const host = url.hostname.replace(/^www\./, "");
      if (host === "youtu.be") return `https://www.youtube-nocookie.com/embed/${encodeURIComponent(url.pathname.slice(1))}`;
      if (host.endsWith("youtube.com")) {
        const id = url.searchParams.get("v") || url.pathname.split("/").filter(Boolean).pop();
        return id ? `https://www.youtube-nocookie.com/embed/${encodeURIComponent(id)}` : "";
      }
      if (host.endsWith("vimeo.com")) {
        const id = url.pathname.split("/").filter(Boolean).pop();
        return id && /^\d+$/.test(id) ? `https://player.vimeo.com/video/${id}` : "";
      }
      if (host.endsWith("spotify.com")) return `https://open.spotify.com/embed${url.pathname}`;
      return "";
    } catch {
      return "";
    }
  };

  async function load() {
    const response = await fetch(`${base}data/portfolio.json?v=work-dates`, { cache: "no-cache" });
    if (!response.ok) throw new Error(`Portfolio data could not be loaded (${response.status}).`);
    const data = await response.json();
    if (document.querySelector("#detail-page")) renderDetail(data);
    else renderHome(data);
  }

  function setProfile(data) {
    const profile = data.profile || {};
    const setText = (selector, value) => {
      const target = document.querySelector(selector);
      if (target && value) target.textContent = value;
    };
    const name = profile.name || "Your Name";
    const heroName = document.querySelector("#hero-name");
    if (heroName?.querySelector(".period")) heroName.firstChild.textContent = name;
    else if (heroName) heroName.textContent = name;
    setText("#profile-role", profile.role || "Your field, discipline, or professional focus");
    setText("#profile-intro", profile.intro || "Add a short professional introduction in profile/profile.json.");
    setText("#profile-kicker", profile.kicker || "ACADEMIC WORK & CURIOSITY");
    setText("#profile-summary", profile.summary || "A considered collection of academic, creative, and technical work.");
    setText("#hero-location", profile.location || "A PERSONAL ARCHIVE");
    setText("#contact-note", profile.contact_note || "For opportunities, thoughtful questions, or a conversation about shared interests.");
    document.title = `${name} — Portfolio`;

    const cv = safeUrl(profile.cv ? `${base}${profile.cv.replace(/^\/+/, "")}` : "");
    const cvLink = document.querySelector("#cv-link");
    if (cv && cvLink) {
      cvLink.href = cv;
      cvLink.hidden = false;
      cvLink.setAttribute("download", "");
    }
    const portrait = document.querySelector("#hero-portrait");
    const initial = document.querySelector("#portrait-initial");
    if (profile.headshot && portrait && initial) {
      const image = document.createElement("img");
      image.src = safeUrl(`${base}${profile.headshot.replace(/^\/+/, "")}`);
      image.alt = profile.headshot_alt || `Portrait of ${name}`;
      if (image.src) {
        initial.replaceWith(image);
        portrait.setAttribute("aria-hidden", "false");
      }
    } else if (initial) initial.textContent = name.split(" ").map(part => part[0]).join("").slice(0, 2);

    const heroLinks = document.querySelector("#hero-links");
    const contactLinks = document.querySelector("#contact-links");
    const profiles = [
      ["Email", profile.email ? `mailto:${profile.email}` : ""],
      ["LinkedIn", safeUrl(profile.linkedin)],
      ["GitHub", safeUrl(profile.github)]
    ].filter(([, href]) => href);
    profiles.forEach(([label, href]) => {
      if (heroLinks) heroLinks.append(link(href, label));
      if (contactLinks) contactLinks.append(link(href, label));
    });

    const biography = document.querySelector("#about-biography");
    if (biography && data.profile_sections?.about) biography.innerHTML = data.profile_sections.about;
    [
      ["education", "education-content", "education-block"],
      ["experience", "experience-content", "experience-block"],
      ["skills", "skills-content", "skills-block"]
    ].forEach(([key, targetId, blockId]) => {
      const target = document.getElementById(targetId);
      const block = document.getElementById(blockId);
      const html = data.profile_sections?.[key];
      if (target && block && html) target.innerHTML = html;
      else if (block) block.hidden = true;
    });
    const interests = document.querySelector("#profile-sections");
    if (interests && data.profile_sections?.interests) {
      interests.append(element("h3", "", "Interests & ambitions"));
      const content = element("div", "prose");
      content.innerHTML = data.profile_sections.interests;
      interests.append(content);
    }
  }

  function makeCard(item, featured = false) {
    const card = element("article", featured ? "featured-card" : "work-card");
    const href = `${base}work/${encodeURIComponent(item.slug)}/`;
    const top = element("div", "card-top");
    top.append(element("span", "work-category", item.category || item.type));
    top.append(element("span", "work-date", item.date || ""));
    card.append(top);
    const heading = element("h3");
    heading.append(link(href, item.title));
    card.append(heading);
    if (item.description) card.append(element("p", "work-description", item.description));
    const bottom = element("div", "card-bottom");
    bottom.append(tags((item.tags || []).slice(0, 4)));
    card.append(bottom);
    return card;
  }

  function renderHome(data) {
    setProfile(data);
    const entries = Array.isArray(data.entries) ? data.entries : [];
    document.querySelector(".archive-tools").hidden = entries.length <= 5;
    const latestSection = document.querySelector("#latest-section");
    const latestHost = document.querySelector("#latest-work");
    const featuredBlock = document.querySelector("#featured-block");
    if (latestSection && latestHost && entries.length > 5) {
      const latest = [...entries].sort((a, b) => (b.date || "").localeCompare(a.date || "") || a.title.localeCompare(b.title)).slice(0, 3);
      latest.forEach((entry) => latestHost.append(makeCard(entry)));
      latestSection.hidden = false;
    }
    const featuredHost = document.querySelector("#featured-work");
    const count = document.querySelector("#work-count");
    const search = document.querySelector("#work-search");
    const subject = document.querySelector("#subject-filter");
    const year = document.querySelector("#year-filter");
    const type = document.querySelector("#type-filter");
    const unique = (values) => [...new Set(values.filter(Boolean))].sort((a, b) => a.localeCompare(b));
    const addOptions = (select, values) => values.forEach((value) => select.add(new Option(value, value)));
    addOptions(subject, unique(entries.map((entry) => entry.subject || entry.category)));
    addOptions(year, unique(entries.map((entry) => entry.year)).sort((a, b) => b.localeCompare(a)));
    addOptions(type, unique(entries.map((entry) => entry.type)));

    const render = () => {
      const query = search.value.trim().toLocaleLowerCase();
      const visible = entries.filter((entry) => {
        const searchable = [entry.title, entry.description, entry.category, entry.subject, entry.institution, ...(entry.tags || []), ...(entry.keywords || [])].join(" ").toLocaleLowerCase();
        return (!query || searchable.includes(query))
          && (!subject.value || (entry.subject || entry.category) === subject.value)
          && (!year.value || entry.year === year.value)
          && (!type.value || entry.type === type.value);
      });
      count.textContent = `${visible.length} ${visible.length === 1 ? "ITEM" : "ITEMS"}`;
      featuredHost.replaceChildren();
      document.querySelector("#work-list").replaceChildren();
      const featuredEntries = visible.filter((entry) => entry.featured).sort((a, b) => a.order - b.order || a.title.localeCompare(b.title));
      const otherEntries = visible.filter((entry) => !entry.featured).sort((a, b) => (b.date || "").localeCompare(a.date || "") || a.title.localeCompare(b.title));
      featuredEntries.forEach((entry) => featuredHost.append(makeCard(entry, true)));
      featuredBlock.hidden = featuredEntries.length === 0;
      const list = document.querySelector("#work-list");
      otherEntries.forEach((entry) => list.append(makeCard(entry)));
      if (!visible.length) list.append(element("p", "empty-state", entries.length ? "No work matches these filters." : "Nothing has been published yet. Add work in the content folders to begin."));
    };
    [search, subject, year, type].forEach((control) => control.addEventListener("input", render));
    [subject, year, type].forEach((control) => control.addEventListener("change", render));
    render();
  }

  function renderDetail(data) {
    const slug = document.body.dataset.entrySlug;
    const item = (data.entries || []).find((entry) => entry.slug === slug);
    const main = document.querySelector("#detail-page");
    if (!item) {
      const section = element("section", "not-found");
      section.append(element("p", "eyebrow", "404 / NOT IN THE ARCHIVE"));
      section.append(element("h1", "", "This page is not here."));
      section.append(element("p", "", "The work may have been unpublished or removed."));
      section.append(link(base, "Return to the portfolio", "button button-dark"));
      main.replaceChildren(section);
      return;
    }
    document.title = `${item.title} — ${data.profile?.name || "Portfolio"}`;
    const metaDescription = document.querySelector('meta[name="description"]');
    if (metaDescription && item.description) metaDescription.content = item.description.slice(0, 155);
    const ogTitle = document.querySelector('meta[property="og:title"]');
    if (ogTitle) ogTitle.content = `${item.title} — ${data.profile?.name || "Portfolio"}`;
    const hero = element("section", "detail-hero");
    hero.append(link(`${base}#work`, "Back to selected work", "back-link"));
    hero.append(element("p", "eyebrow", `${item.category || item.type} / ${item.subject || "Selected work"}`));
    hero.append(element("h1", "", item.title));
    if (item.description) hero.append(element("p", "detail-description", item.description));
    const metadata = element("div", "detail-meta");
    [item.date, item.institution, item.grade ? `Grade: ${item.grade}` : ""].filter(Boolean).forEach((value) => metadata.append(element("span", "", value)));
    hero.append(metadata);

    const layout = element("section", "detail-layout");
    const content = element("article", "detail-content");
    if (item.thumbnail) {
      const image = element("img", "detail-thumbnail");
      image.src = `${base}${item.thumbnail}`;
      image.alt = item.thumbnail_alt || `Artwork for ${item.title}`;
      content.append(image);
    }
    if (item.type === "video" || item.type === "podcast") {
      const embedUrl = item.embed_url || getEmbed(item.external_link || "");
      if (embedUrl) {
        const frame = element("iframe", "media-embed");
        frame.src = embedUrl;
        frame.title = `${item.type === "video" ? "Video" : "Podcast"}: ${item.title}`;
        frame.loading = "lazy";
        frame.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";
        frame.allowFullscreen = true;
        frame.referrerPolicy = "strict-origin-when-cross-origin";
        content.append(frame);
      } else if (item.media_url && item.type === "podcast") {
        const audio = element("audio", "audio-embed");
        audio.controls = true;
        audio.preload = "metadata";
        audio.src = /^https?:\/\//i.test(item.media_url) ? item.media_url : `${base}${item.media_url}`;
        audio.setAttribute("aria-label", `Audio player: ${item.title}`);
        content.append(audio);
      } else if (item.media_url && item.type === "video") {
        const video = element("video", "media-embed");
        video.controls = true;
        video.preload = "metadata";
        video.playsInline = true;
        video.src = /^https?:\/\//i.test(item.media_url) ? item.media_url : `${base}${item.media_url}`;
        video.setAttribute("aria-label", `Video player: ${item.title}`);
        content.append(video);
      }
    }
    if (item.reader_url) {
      const frame = element("iframe", "document-frame");
      frame.src = `${base}${item.reader_url}#view=FitH`;
      frame.title = `PDF reader: ${item.title}`;
      content.append(frame);
    }
    if (item.body_html) {
      const body = element("div", "prose");
      body.innerHTML = item.body_html;
      content.append(body);
    }
    if (item.transcript_html) {
      const transcript = element("section", "transcript");
      transcript.append(element("h2", "", "Transcript"));
      const transcriptBody = element("div", "prose");
      transcriptBody.innerHTML = item.transcript_html;
      transcript.append(transcriptBody);
      content.append(transcript);
    }
    if (!content.childElementCount) content.append(element("p", "empty-state", "Add a description or supporting content in this entry's Markdown file."));

    const sidebar = element("aside", "detail-sidebar");
    if ((item.tags || []).length) {
      sidebar.append(element("p", "eyebrow", "TOPICS"));
      sidebar.append(tags(item.tags));
    }
    const actions = element("div", "detail-actions");
    if (item.file_url && item.type !== "podcast") actions.append(link(`${base}${item.file_url}`, item.reader_url === item.file_url ? "Open full PDF" : "Open attached file", "button button-dark"));
    if (item.type === "podcast" && item.file_url) actions.append(link(`${base}${item.file_url}`, "Open audio file", "button"));
    if (item.external_link) actions.append(link(item.external_link, "Visit external work", "button button-dark"));
    (item.documents || []).forEach((document) => actions.append(link(`${base}${document.path}`, `${document.title || "Supporting document"}`, "button button-dark")));
    if (item.reader_url) {
      const download = link(`${base}${item.reader_url}`, "Download PDF", "button");
      download.download = "";
      actions.append(download);
    }
    if (actions.childElementCount) sidebar.append(actions);
    layout.append(content, sidebar);
    main.replaceChildren(hero, layout);
  }

  load().catch((error) => {
    if (workList) workList.replaceChildren(element("p", "empty-state", `The portfolio could not be loaded: ${error.message}`));
    const detail = document.querySelector("#detail-page");
    if (detail) detail.textContent = `The portfolio could not be loaded: ${error.message}`;
  });
})();
