# Multiple productions

Keep three kinds of work separate.

| Location | Contents | Use |
| --- | --- | --- |
| Shared repository | Renderer, Windows launcher, examples and tests | Version these once and use them across productions. |
| Production folder | Local manifest, scenes, source art, dialogue, references, permissions and project-specific tests | Give access only to the production team. |
| Output folder | Recipe, rendered frames and verification receipts | Review locally. Archive selected masters separately. |

## Adding another niche

1. Create a sibling directory for the new production. Keep it outside the shared checkout.
2. Copy the example manifest. Add one entry per shot using a plain lower-case identifier. Use relative paths inside the new directory.
3. Define the visual rules, approved characters, editorial checks, rights and review criteria in that project.
4. Test a frame that exercises the costly elements. Check the camera, aspect ratio, lighting and memory use.
5. Record the shared repository commit in the production notes. Render the sequence and review the result prior to release.

For example, a practical tutorial may start with a vertical presenter shot and cut to a recording. A history programme may use an entirely different cast and a widescreen establishing shot. Both use the same renderer and can keep different art, editorial policies, distribution rights and publishing schedules.

## Development sequence

The first delivery covers manifest-driven frame rendering, device selection, resumable output and tests. Later changes can add independent modules for storyboards, asset catalogues, editorial review, sound and delivery. Only move a project-specific feature into the shared code once another production can use it.

## Before any public push

Review the staged files and the history being pushed. Keep working scenes, source recordings, identity details, commercial references, unpublished stories, credentials and generated media outside the shared repository. Ignore patterns are an extra safeguard and cannot remove already tracked content. Use a separate private store for large assets. No upload or publishing command runs as part of rendering.
