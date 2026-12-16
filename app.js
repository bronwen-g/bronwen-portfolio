(() => {
  const config = window.PORTFOLIO_CONFIG;
  const paperList = document.querySelector("#paper-list");
  const mediaList = document.querySelector("#media-list");
  const paperCount = document.querySelector("#paper-count");
  const searchInput = document.querySelector("#paper-search");
  let papers = [];

  const configured = config?.supabaseUrl?.includes(".supabase.co")
    && !config.supabaseUrl.includes("YOUR_PROJECT_ID")
    && config.supabaseAnonKey
    && !config.supabaseAnonKey.includes("YOUR_SUPABASE_ANON_KEY");

  if (!configured || !window.supabase) {
    showSetupMessage();
    return;
  }

  const client = window.supabase.createClient(config.supabaseUrl, config.supabaseAnonKey);

  function showSetupMessage() {
    paperList.innerHTML = '<p class="empty-state">Your archive is ready to connect. Add your Supabase project details in <code>config.js</code> to publish papers and media.</p>';
    mediaList.innerHTML = '<p class="empty-state">Connect Supabase to publish audio and video.</p>';
    paperCount.textContent = "0 PAPERS";
  }

  function textElement(tag, className, value) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    element.textContent = value ?? "";
    return element;
  }

  function renderPapers() {
    const query = searchInput.value.trim().toLocaleLowerCase();
    const visible = papers.filter((paper) =>
      [paper.title, paper.authors, paper.abstract, paper.venue, paper.year]
        .some((value) => String(value ?? "").toLocaleLowerCase().includes(query))
    );
    paperCount.textContent = `${visible.length} ${visible.length === 1 ? "PAPER" : "PAPERS"}`;
    paperList.replaceChildren();

    if (!visible.length) {
      paperList.append(textElement("p", "empty-state", papers.length ? "No papers match that search." : "No papers have been added yet."));
      return;
    }

    visible.forEach((paper, index) => {
      const article = document.createElement("article");
      article.className = "paper-card";
      article.append(textElement("span", "paper-number", String(index + 1).padStart(2, "0")));
      const body = document.createElement("div");
      body.className = "paper-body";
      body.append(textElement("h3", "", paper.title));
      body.append(textElement("p", "paper-authors", paper.authors));
      body.append(textElement("p", "paper-abstract", paper.abstract));
      const meta = document.createElement("div");
      meta.className = "paper-meta";
      const details = [paper.venue, paper.year].filter(Boolean).join(" · ");
      if (details) meta.append(textElement("span", "", details));
      if (paper.citation_url) {
        try {
          const url = new URL(paper.citation_url);
          if (url.protocol === "https:" || url.protocol === "http:") {
            const link = textElement("a", "citation-link", "View citation ↗");
            link.href = url.href;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            meta.append(link);
          }
        } catch {
          // Invalid citation URLs are omitted from the public card.
        }
      }
      body.append(meta);
      article.append(body);
      article.append(textElement("span", "paper-arrow", "↗"));
      paperList.append(article);
    });
  }

  function renderMedia(items) {
    mediaList.replaceChildren();
    if (!items.length) {
      mediaList.append(textElement("p", "empty-state", "No media has been added yet."));
      return;
    }

    items.forEach((item, index) => {
      const card = document.createElement("article");
      card.className = "media-card";
      const top = document.createElement("div");
      top.className = "media-topline";
      top.append(textElement("span", "media-type", item.media_type === "video" ? "VIDEO" : "AUDIO"));
      top.append(textElement("span", "media-index", String(index + 1).padStart(2, "0")));
      card.append(top);
      card.append(textElement("h3", "", item.title));
      if (item.description) card.append(textElement("p", "media-description", item.description));
      const { data } = client.storage.from("public-media").getPublicUrl(item.storage_path);
      const player = document.createElement(item.media_type === "video" ? "video" : "audio");
      player.controls = true;
      player.preload = "metadata";
      player.setAttribute("controlsList", "nodownload");
      player.setAttribute("disablePictureInPicture", "");
      player.src = data.publicUrl;
      player.setAttribute("aria-label", `${item.media_type === "video" ? "Video" : "Audio"}: ${item.title}`);
      card.append(player);
      mediaList.append(card);
    });
  }

  async function loadArchive() {
    const [paperResult, mediaResult] = await Promise.all([
      client.from("papers").select("id,title,authors,abstract,year,venue,citation_url,created_at").order("year", { ascending: false }),
      client.from("media").select("id,title,description,media_type,storage_path,created_at").order("created_at", { ascending: false })
    ]);

    if (paperResult.error || mediaResult.error) {
      const error = paperResult.error ?? mediaResult.error;
      paperList.replaceChildren(textElement("p", "empty-state", `Could not load the archive: ${error.message}`));
      mediaList.replaceChildren(textElement("p", "empty-state", "Media could not be loaded."));
      return;
    }
    papers = paperResult.data ?? [];
    renderPapers();
    renderMedia(mediaResult.data ?? []);
  }

  searchInput.addEventListener("input", renderPapers);
  loadArchive().catch((error) => {
    paperList.replaceChildren(textElement("p", "empty-state", `Could not load the archive: ${error.message}`));
    mediaList.replaceChildren(textElement("p", "empty-state", "Media could not be loaded."));
  });
})();
