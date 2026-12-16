# Academic Portfolio

A public research portfolio with an administrator-only uploader. Paper citation details are public, while paper PDFs stay in private storage. Audio and video files can be played from the public site.

## Set up Supabase

1. Create a Supabase project.
2. In **Project Settings → API**, copy the project URL and anon/publishable key into `config.js`. These values are intended for browser use. **Never put a service-role key in this repository.**
3. In the Supabase **SQL Editor**, run [`supabase/schema.sql`](supabase/schema.sql).
4. Create an administrator account under **Authentication → Users**.
5. In the SQL Editor, grant that account the admin role (replace the email):

   ```sql
   update auth.users
   set raw_app_meta_data = coalesce(raw_app_meta_data, '{}'::jsonb) || '{"role":"admin"}'::jsonb
   where email = 'you@example.com';
   ```

   Sign out and back in after changing the role so the session token refreshes.
6. Open `/admin.html`, sign in, and add papers or media. Paper PDFs are uploaded to the private `private-papers` bucket; only their citation metadata is returned publicly. Audio/video are stored in the public `public-media` bucket and limited to 50 MB per file by the included schema.

The database and storage policies restrict uploads to authenticated accounts whose **app metadata** has `role: admin`. Do not grant the role through user-editable metadata.

## Publish

The included GitHub Actions workflow deploys the static site to GitHub Pages whenever `main` is updated and attempts to enable Pages automatically. If that is blocked, open **Settings → Pages** and set the build/deployment source to **GitHub Actions**. The site URL is `https://bronwen-g.github.io/academic-portfolio/`.

## Notes

- Public visitors see paper title, authors, abstract, year, venue, and an optional citation link. PDF files are not linked and cannot be read from the public site.
- Media players omit their download controls, but public media files are still publicly retrievable by URL; browser controls cannot prevent that. Do not upload media that must remain private.
- Upload limits can be adjusted in the Supabase Storage settings and `supabase/schema.sql`, subject to your Supabase plan.
