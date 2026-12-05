Build me "Compiled": an animated, tap-through story of my year on GitHub, in the Compiled style by Arpit Dubey (@thebedroomprogrammer).

My GitHub username: YOUR_USERNAME
Period: 1 January of this year to today.

1. GATHER MY REAL DATA
- If the `gh` CLI is installed and signed in, use it, since that includes my private work:
  - GraphQL `contributionsCollection` for this year (contribution calendar, totals, restrictedContributionsCount), plus the yearly contribution total for every year since my account was created.
  - Every commit I authored this year from `search/commits?q=author:YOUR_USERNAME+author-date:START..END`. Go one month at a time, 100 per page, with about 2 seconds between calls (search stops at 1,000 results per query, so split any month that has more). On a secondary rate limit, wait and retry. Keep the sha, repo, private flag, author date with its time-zone offset, and the first line of the message. Remove duplicates by sha.
  - Pull requests opened, merged and reviewed, this year and last year, from the `total_count` of `search/issues` (`type:pr author:`, `is:merged`, `reviewed-by:`).
  - `repos/{owner}/{repo}/languages` for every repo I committed to, and my avatar.
- Without `gh`, use the public REST API (profile, repos, languages, commit search for public repos, at about 10 requests a minute) and the public calendar at https://github.com/users/YOUR_USERNAME/contributions. Say on the summary card that only public activity is counted.
- Leave out commits that are clearly automated or synthetic: bots, auto-generated messages like "Added line N", repos made only to fill the contribution graph. Don't mention them on the page, but tell me afterwards what you excluded and how many commits.
- Convert every time to my local time zone (the most common offset in my commits) and name it on the summary card.
- Privacy: never show commit messages from private repos. Single words and counts are fine. Ask me before naming private repos on the page.

2. WORK OUT THE STATS
Skip any card the data can't support, and never invent or round a number into something untrue.
- Total commits, change on last year, average per day
- Contributions per year since I joined
- Active days, longest streak of consecutive days with a commit, biggest single day
- Top repo and its share of my commits, and my top 5 repos
- Top languages, weighted by commits per repo times each repo's language share
- Commits by hour (24), weekday and month; peak hour; share after 8 PM
- My latest night: the latest commit between midnight and 5 AM, and what came right after it
- Pull requests opened, merged and reviewed, with the change on last year
- Most-used first words of my commit messages (skip "merge" and ticket IDs like ABC-123), and how many distinct ticket IDs I referenced
- A playful coding persona drawn from the data (for example Midnight Shipper, Weekend Warrior, Dawn Patrol or Reviewer-in-Chief), with one line on why

3. THE CARDS, IN THIS ORDER
1) Intro: my avatar in a tilted square over a field of squares, "<first name>, your year has compiled."
2) Years on GitHub: one bar per year since I joined, this year highlighted with a counting label
3) Total commits: a big count-up, then one tiny square per commit, stacked month by month on a canvas
4) Calendar: 12 mini month grids, cells shaded by commits that day, filling in day by day, with streak and biggest day
5) Number one repo: its name huge, plus a 10x10 waffle of its share of my commits
6) Top 5 repos: ranked rows with language and commit count
7) Top language: its name huge on a card in that language's own colour, runners-up below, its name scrolling as outlined type at the bottom
8) The clock: a 24-hour radial bar chart, night hours highlighted, share after 8 PM in the centre
9) Latest night: the time huge with a blinking colon, and a pixel sunrise that rises while stars fade
10) Rhythm: weekday bars and month columns, busiest of each highlighted
11) Pull requests: squares for opened (unmerged ones outlined) beside squares for reviewed
12) Most-used commit words, each set at a size scaled to its count
13) Persona: a pixel-art symbol for it, its name and the reason
14) Summary card (described below)

4. THE COMPILED STYLE
- Call it "Compiled '26" (use this year's two digits). Don't call it Wrapped, and don't use Spotify's name, logo, green or fonts.
- One 9:16 story card, centred on a stage tinted to a dark shade of the current card's colour, with round previous/next arrow buttons beside it. On screens under 600px wide the card fills the screen. Size the type in container units (cqw) so everything scales with the card.
- Each card is one flat field of colour, never a gradient:
  tomato #ff5233 with ink #1c0904 · cobalt #2b44ff with white · butter #ffd93b with ink #1b1500 · moss #0c4a30 with mint #eaffd9 (calendar cells #2f8a5c, #55b876, #93e08c, #d8ffb0) · pink #ffa6d0 with ink #2a0518 · night #141216 with white and accent #ff6a4d · dawn #ff9f5a with ink #2a1000 · the top language's own colour for its card.
- Type: Archivo from Google Fonts, loaded with the width axis (wdth 62..125, wght 400..900). Headlines and big numbers at weight 900, font-stretch 125%, tight letter-spacing. Body text Archivo 500.
- Every graphic is built from small rounded squares, like contribution-graph cells.
- Story controls: thin progress bars across the top; auto-advance after 7 to 9 seconds per card; tap the right 70% of the card for next and the left 30% for back; hold anywhere to pause; a pause button; arrow keys and the space bar. The last card doesn't auto-advance.
- Animation with GSAP 3.12.5 from cdnjs: headline words slide up out of masks, numbers count up, squares pop in with grid staggers, bars grow from their base, canvas square stacks fill up. Build each card's timeline inside its own gsap.context and revert it when the card is left. Respect prefers-reduced-motion: no autoplay, and show each card in its finished state.
- Summary card: avatar, name and handle, four colour tiles (commits, pull requests, reviews, active days), top repos, top languages, persona and peak hour, Replay and "Copy summary" buttons, and one line saying where the data came from and the time zone.

5. CREDIT (KEEP THIS)
- On the intro card, a small line: "Compiled template by @thebedroomprogrammer".
- At the bottom of the summary card: "Template by Arpit Dubey" with these three links:
  GitHub https://github.com/thebedroomprogrammer
  LinkedIn https://www.linkedin.com/in/thebedroomprogrammer/
  Instagram https://www.instagram.com/byarpitd/
  Make them plain <a href> links with target="_blank" rel="noopener", and make sure tapping them doesn't move the story.

6. DELIVER
- One self-contained HTML file: data inlined as JavaScript, the avatar embedded as a base64 data URI (remote images may be blocked), and only GSAP and Google Fonts loaded from outside.
- Check it at phone size (375x812) and laptop size, and fix any text that overflows or wraps badly.
- Publish it as an artifact if you can; otherwise give me the file.
- Finish by listing my headline numbers and anything you excluded.
