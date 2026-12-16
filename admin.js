(() => {
  const config = window.PORTFOLIO_CONFIG;
  const loginPanel = document.querySelector("#login-panel");
  const workspace = document.querySelector("#workspace");
  const message = document.querySelector("#form-message");
  const loginForm = document.querySelector("#login-form");
  const paperForm = document.querySelector("#paper-form");
  const mediaForm = document.querySelector("#media-form");
  const signOutButton = document.querySelector("#sign-out");
  const adminEmail = document.querySelector("#admin-email");

  const configured = config?.supabaseUrl?.includes(".supabase.co")
    && !config.supabaseUrl.includes("YOUR_PROJECT_ID")
    && config.supabaseAnonKey
    && !config.supabaseAnonKey.includes("YOUR_SUPABASE_ANON_KEY");

  if (!configured || !window.supabase) {
    loginPanel.innerHTML = '<h2>Connect your Supabase project</h2><p class="form-help">Add your project URL and anon key to <code>config.js</code>, then follow the setup guide in the repository README.</p>';
    return;
  }

  const client = window.supabase.createClient(config.supabaseUrl, config.supabaseAnonKey);
  const maxFileSize = 50 * 1024 * 1024;
  function setMessage(text, isError = false) {
    message.textContent = text;
    message.classList.toggle("is-error", isError);
    message.classList.toggle("is-success", !isError && Boolean(text));
  }

  function setBusy(form, busy) {
    const submit = form.querySelector('button[type="submit"]');
    submit.disabled = busy;
    submit.textContent = busy ? "Saving…" : submit.dataset.label;
  }

  document.querySelectorAll('form button[type="submit"]').forEach((button) => {
    button.dataset.label = button.textContent.trim();
  });

  function showUser(user) {
    const isAdmin = user?.app_metadata?.role === "admin";
    loginPanel.hidden = isAdmin;
    workspace.hidden = !isAdmin;
    adminEmail.textContent = isAdmin ? user.email : "";
    if (user && !isAdmin) {
      setMessage("This account does not have administrator access.", true);
    }
  }

  async function requireAdmin() {
    const { data, error } = await client.auth.getUser();
    if (error) throw error;
    if (!data.user) throw new Error("Please sign in again.");
    return data.user;
  }

  async function uploadAndInsert(form, bucket, row, table) {
    const file = form.elements.file.files[0];
    if (!file) throw new Error("Choose a file to upload.");
    if (file.size > maxFileSize) throw new Error("Files must be 50 MB or smaller.");

    const user = await requireAdmin();
    const storagePath = `${user.id}/${crypto.randomUUID()}`;
    const { error: uploadError } = await client.storage.from(bucket).upload(storagePath, file, {
      contentType: file.type,
      upsert: false
    });
    if (uploadError) throw uploadError;

    const record = table === "media"
      ? { ...row, storage_path: storagePath }
      : row;
    const { data: inserted, error: insertError } = await client.from(table)
      .insert(record)
      .select("id")
      .single();
    if (insertError) {
      const { error: cleanupError } = await client.storage.from(bucket).remove([storagePath]);
      if (cleanupError) {
        throw new Error(`${insertError.message} The uploaded file could not be cleaned up: ${cleanupError.message}`);
      }
      throw insertError;
    }

    if (table === "papers") {
      const { error: fileRecordError } = await client.from("paper_files").insert({
        paper_id: inserted.id,
        private_pdf_path: storagePath,
        created_by: user.id
      });
      if (fileRecordError) {
        const [paperCleanup, fileCleanup] = await Promise.all([
          client.from("papers").delete().eq("id", inserted.id),
          client.storage.from(bucket).remove([storagePath])
        ]);
        const cleanupErrors = [paperCleanup.error, fileCleanup.error].filter(Boolean);
        const cleanupMessage = cleanupErrors.length
          ? ` Cleanup also failed: ${cleanupErrors.map((error) => error.message).join("; ")}`
          : "";
        throw new Error(`${fileRecordError.message}${cleanupMessage}`);
      }
    }
    form.reset();
  }

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    setMessage("");
    setBusy(loginForm, true);
    const formData = new FormData(loginForm);
    try {
      const { data, error } = await client.auth.signInWithPassword({
        email: formData.get("email"),
        password: formData.get("password")
      });
      if (error) throw error;
      showUser(data.user);
      if (data.user.app_metadata?.role === "admin") {
        setMessage("Signed in. Uploads are available to administrator accounts.");
      } else {
        const { error: signOutError } = await client.auth.signOut();
        if (signOutError) setMessage(signOutError.message, true);
      }
    } catch (error) {
      setMessage(error.message, true);
    } finally {
      setBusy(loginForm, false);
    }
  });

  signOutButton.addEventListener("click", async () => {
    try {
      const { error } = await client.auth.signOut();
      if (error) throw error;
      showUser(null);
      setMessage("You have signed out.");
    } catch (error) {
      setMessage(error.message, true);
    }
  });

  paperForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    setMessage("");
    setBusy(paperForm, true);
    const formData = new FormData(paperForm);
    const year = Number(formData.get("year"));
    const citationUrl = String(formData.get("citation_url") ?? "").trim();
    try {
      if (!Number.isInteger(year) || year < 1000 || year > 9999) {
        throw new Error("Enter a valid four-digit publication year.");
      }
      if (citationUrl && !["http:", "https:"].includes(new URL(citationUrl).protocol)) {
        throw new Error("Citation links must use http or https.");
      }
      const file = formData.get("file");
      if (!file?.name.toLowerCase().endsWith(".pdf") || file.type !== "application/pdf") {
        throw new Error("Choose a PDF file.");
      }
      await uploadAndInsert(paperForm, "private-papers", {
        title: String(formData.get("title")).trim(),
        authors: String(formData.get("authors")).trim(),
        abstract: String(formData.get("abstract")).trim(),
        year,
        venue: String(formData.get("venue") ?? "").trim() || null,
        citation_url: citationUrl || null
      }, "papers");
      setMessage("Paper added to the public archive. Its PDF remains private.");
    } catch (error) {
      setMessage(error.message, true);
    } finally {
      setBusy(paperForm, false);
    }
  });

  mediaForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    setMessage("");
    setBusy(mediaForm, true);
    const formData = new FormData(mediaForm);
    const file = formData.get("file");
    try {
      if (!file?.type.startsWith("audio/") && !file?.type.startsWith("video/")) {
        throw new Error("Choose a supported audio or video file.");
      }
      await uploadAndInsert(mediaForm, "public-media", {
        title: String(formData.get("title")).trim(),
        description: String(formData.get("description") ?? "").trim() || null,
        media_type: file.type.startsWith("video/") ? "video" : "audio"
      }, "media");
      setMessage("Media added to the public archive.");
    } catch (error) {
      setMessage(error.message, true);
    } finally {
      setBusy(mediaForm, false);
    }
  });

  client.auth.getSession().then(({ data, error }) => {
    if (error) {
      setMessage(error.message, true);
      return;
    }
    showUser(data.session?.user ?? null);
  }).catch((error) => {
    setMessage(error.message, true);
  });
})();
