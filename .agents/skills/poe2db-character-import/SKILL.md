---
name: poe2db-character-import
description: Import a player's own PoE2 character (gear, gems, passive tree) into PoB2 through poe2db.tw. Use when someone asks to look at, check, analyse or optimise "my character", "my build", "我的角色", "我的 build", "我現在穿什麼" or similar, plays on the Taiwan (台服) or international server, and has not pasted a PoB code. The player signs in on poe2db.tw themselves; the agent then syncs the character and reads its PoB code.
---

# Import a character through poe2db.tw

GGG's official API does not give third parties PoE2 character data without OAuth, so use
**poe2db.tw** (流亡2編年史). After the player links their account there, poe2db shows each
character's PoB code. This works for the Taiwan server (`pathofexile.tw`) and for international.

The skill works for any player. Never hard-code an account or character name. Ask which
character to import when there is more than one.

## Rules

- **The player signs in themselves.** Never type a password, Steam/GGG credential or 2FA code,
  and never approve an OAuth screen for them. Open the page, hand the browser over, and wait
  until they say they're done.
- **Read the character list from the page.** Don't guess character names.
- If the page shows a **401** error, have the player log out (`登出`) on poe2db and sign in
  again.

## Steps

Use whichever browser tool the session has. Prefer one that keeps the player's own sign-ins
(for example ego-browser), because poe2db may already be linked there.

1. **Open** `https://poe2db.tw/tw/account`.
   - If the `登入/Login` box already shows an account such as `Name#1234@tw`, skip to step 3.
     `@tw` means the Taiwan server; no suffix means international.
   - Otherwise go to step 2.
2. **Have the player sign in.** Ask them to click the Taiwan (台服) or international login in the
   `登入/Login` box and finish the GGG authorization page. Then hand them the browser and wait.
3. **Open the character list** at `https://poe2db.tw/poe_profile` (`流亡2角色`).
   - The table columns are name, class, level, league and Stamp (last sync time).
   - If the character is missing or the list is stale, click **Refresh character list**
     (`#refreshCharacterList`). It calls `/api/requestRefreshCharacterList` and reloads the page.
4. **Sync the character.** Click **Sync** in that character's row: `button.refreshCharacter`,
   whose `data-character` is the name. It calls `/api/requestRefreshCharacter?character=<name>`.
   Wait until that row's Stamp changes.
5. **Read the PoB code.** Open `https://poe2db.tw/poe_build?name=<url-encoded name>`.
   - The code is the value of the `#pobCode` input; the `複製` button copies it.
   - Save the code to a file. Don't paste it into chat, because it is about 5 KB.
   - Read the level, class and timestamp at the top of the page and show them to the player so
     they can confirm it is the right character.
6. **Load it into PoB2:**

   ```bash
   poe2 pob load <code-file-or-code> --slot <character-name> --json
   ```

   - If the build has more than one main skill, ask which skill to optimise. Then reload with
     `--skill-group <n>` (the group number from the load output).
   - Then run `poe2 pob audit --slot <character-name> --json` before suggesting anything.

## Known issues

- **The PoB code can lag behind the game.** The Stamp in the list can update while the build
  page still shows an older snapshot; the timestamp under the character name is the snapshot
  time. If the player says the gear is out of date:
  - Ask them to log out to character selection or change zones, so GGG saves the character.
  - Then sync again.
  - If it is still old, ask them to copy a fresh PoB code from the page or from PoB2 and paste
    it.
- **Taiwan exports can keep zh-TW base names.** Some item bases come out in Chinese (for example
  `鉚釘長靴`), and PoB2 cannot recognise them, so that item drops its base stats.
  - After loading, compare the item list with the audit.
  - For any base that didn't resolve, look up the English name with
    `poe2 translate "<中文底材>" --to en`.
  - Decode the code to XML (`poe2 pob export --slot <name> --format xml`, or decode the code
    directly), replace the base line, and load the fixed XML.
- **League names are zh-TW on Taiwan,** for example `瓦爾克拉斯征服者` = Conquerors of
  Wraeclast. Run `poe2 init tw` first so trade lookups go to `pathofexile.tw`.
- **Characters without a sync** have an empty Stamp and no build page. Run step 4 first.

## Privacy

The character list and PoB code belong to the player. Keep them in the session's scratch or
cache folder, and never send the account name or the code to any other site. poe2db's `Share`
button makes a public link; use it only if the player asks.
