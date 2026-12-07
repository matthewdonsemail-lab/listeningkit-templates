# Rules for agents in listeningkit-templates

These rules are for any agent that builds or edits the EffectCraft projects in this repository. Read
[`README.md`](README.md) for how the templates are generated and built.

## Editing a project that is open in EffectCraft

When a project is open in the EffectCraft window (driven over the bridge, `effectcraft-cli ... --bridge 9877`),
change only what the edit needs. Never tear down and rebuild a comp to change part of it.

**Why:** EffectCraft keeps rendered frames and processed layers in memory, and reuses them for every layer and
frame an edit doesn't touch. The preview also keeps earlier versions of the project to tell what an edit changed;
after a normal edit those versions share every unchanged layer, so they cost almost nothing.

A rebuild (delete every layer, then add them all again) defeats all of that, even when the result is identical:

- **Memory:** every layer is a new object, so nothing is shared. Each kept version holds its own full copy of
  the comp, and the preview keeps up to 64 versions. This is what ran the GUI out of memory while the
  Kinahan beats were being built.
- **Preview:** every cached frame of the comp counts as changed and renders again, so playback stalls.

The rules:

1. **Update what exists.** Read the comp first (`comp.info`), then change existing layers by id with
   `prop.set`, `prop.setExpression`, `layer.timing`, `layer.setSwitch`, `layer.rename`, `layer.arrange` and the
   like. Add only the layers that are new; remove (`edit.clear`) only the layers that should go.
2. **Never clear a whole comp or a whole group of layers to rebuild it.** No `edit.clear` of every layer of a
   precomp followed by re-adding them, and no "delete all the cameras and make new ones" when only their values
   change. Set the new values on the layers that are already there.
3. **Edit only what was asked.** When matt asks for a change ("make the second shot longer", "move the
   highlight up"), make exactly that edit on the layers it concerns, and nothing else. Don't re-run a script
   that sets up the whole beat to apply a change: that rebuilds everything the script owns. The `p0*.py` scripts in
   `projects/kinahan-true-crime` built each beat the first time; they are not the way to change a beat afterwards.
4. **Batch each edit.** Send one change as one `run --commands` batch, as the scripts already do, not one command
   per call.
5. **Don't reload footage unless the file changed on disk.** `file.reloadFootage` currently empties the whole
   layer cache, not just that file's entries, so everything renders again. Call it only after the file itself was
   rewritten.
6. **Don't rewrite the `.ecproj` on disk while it is open.** Edit through the bridge. When the open window picks up
   an external save, it reloads the whole project, which costs a full re-cache.

## Building from scratch

Rebuilding a whole project from its command files is fine **when the project is closed** in EffectCraft. That is
how `textAnimations/build.sh` works (see [Rebuilding](README.md#rebuilding)). The rules above are about edits to a
project someone has open.

## Git

- Stage only the files you changed. This repository often has other work in progress; never `git add -A`.
- Commit and push only when asked.
