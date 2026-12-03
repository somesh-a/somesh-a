<div align="center">

<!-- Animated Profile Header -->
<a href="https://github.com/somesh-a">
  <img src="profile/cards/header.svg" alt="Someshwaran Arumugam (@somesh-a) — AI Engineer, Data Scientist & Data Analyst" width="100%" />
</a>

<br />

<!-- Introduction / Interactive Chat Card -->
<img src="profile/cards/intro-chat.svg" alt="Introduction and background chat card for Someshwaran Arumugam" width="100%" />

<br />

<!-- 36-Tool Technology Stack -->
<img src="profile/cards/tech-stack.svg" alt="36-tool AI, Data Science, BI, and Cloud technology stack" width="100%" />

<br />

<!-- GitHub Statistics & Language Distribution -->
<table>
  <tr>
    <td width="50%" valign="top">
      <img src="profile/cards/github-stats.svg" alt="GitHub Statistics" width="100%" />
    </td>
    <td width="50%" valign="top">
      <img src="profile/cards/languages.svg" alt="Language Distribution" width="100%" />
    </td>
  </tr>
</table>

<!-- Contribution Streak & 60-Day Activity Ribbon -->
<table>
  <tr>
    <td width="50%" valign="top">
      <img src="profile/cards/streak.svg" alt="Contribution Streak" width="100%" />
    </td>
    <td width="50%" valign="top">
      <img src="profile/cards/activity-ribbon.svg" alt="60-Day Activity Ribbon" width="100%" />
    </td>
  </tr>
</table>

<!-- Contribution Tetris Calendar -->
<img src="profile/cards/tetris.svg" alt="Contribution Tetris Calendar" width="100%" />

<br />

<!-- Trophy Cabinet (Verified Certifications & Awards) & GitHub Achievements -->
<img src="profile/cards/trophies.svg" alt="Trophy Cabinet — Certifications and Achievements" width="100%" />

<br />

<img src="profile/cards/achievements.svg" alt="GitHub Activity Milestones" width="100%" />

<br />

<!-- Competitive Programming Cards (Clearly Labelled Placeholders) -->
<table>
  <tr>
    <td width="50%" valign="top">
      <a href="https://leetcode.com/u/PLACEHOLDER_LEETCODE_HANDLE" title="Placeholder — replace with your verified LeetCode URL">
        <img src="profile/cards/cp-leetcode.svg" alt="LeetCode Profile (Placeholder)" width="100%" />
      </a>
    </td>
    <td width="50%" valign="top">
      <a href="https://www.codechef.com/users/PLACEHOLDER_CODECHEF_HANDLE" title="Placeholder — replace with your verified CodeChef URL">
        <img src="profile/cards/cp-codechef.svg" alt="CodeChef Profile (Placeholder)" width="100%" />
      </a>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="https://www.geeksforgeeks.org/user/PLACEHOLDER_GFG_HANDLE/" title="Placeholder — replace with your verified GeeksforGeeks URL">
        <img src="profile/cards/cp-geeksforgeeks.svg" alt="GeeksforGeeks Profile (Placeholder)" width="100%" />
      </a>
    </td>
    <td width="50%" valign="top">
      <a href="https://www.hackerrank.com/profile/PLACEHOLDER_HACKERRANK_HANDLE" title="Placeholder — replace with your verified HackerRank URL">
        <img src="profile/cards/cp-hackerrank.svg" alt="HackerRank Profile (Placeholder)" width="100%" />
      </a>
    </td>
  </tr>
</table>

<!-- Four Featured Projects -->
<table>
  <tr>
    <td width="50%" valign="top">
      <a href="https://github.com/somesh-a?tab=repositories">
        <img src="profile/cards/project-airline.svg" alt="Airline Passenger Analysis" width="100%" />
      </a>
    </td>
    <td width="50%" valign="top">
      <a href="https://github.com/somesh-a?tab=repositories">
        <img src="profile/cards/project-attrition.svg" alt="Employee Attrition Prediction" width="100%" />
      </a>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="https://github.com/somesh-a?tab=repositories">
        <img src="profile/cards/project-walmart.svg" alt="Walmart Sales Forecasting" width="100%" />
      </a>
    </td>
    <td width="50%" valign="top">
      <a href="https://github.com/somesh-a?tab=repositories">
        <img src="profile/cards/project-ipl.svg" alt="IPL 2023 Stats Tracker" width="100%" />
      </a>
    </td>
  </tr>
</table>

<!-- Social Links -->
<img src="profile/cards/socials.svg" alt="Connect with Someshwaran Arumugam" width="100%" />

<p>
  <a href="mailto:asomesh72@gmail.com"><strong>Email: asomesh72@gmail.com</strong></a>
  &nbsp;&bull;&nbsp;
  <a href="https://github.com/somesh-a"><strong>GitHub: @somesh-a</strong></a>
  &nbsp;&bull;&nbsp;
  <a href="https://www.linkedin.com/in/somesh-waran-a-a34457273"><strong>LinkedIn: Someshwaran A</strong></a>
</p>

<p>
  <sub>
    Coding Profiles (Placeholders — awaiting verified handles &amp; stats):
    <a href="https://leetcode.com/u/PLACEHOLDER_LEETCODE_HANDLE">LeetCode [Placeholder]</a> &middot;
    <a href="https://www.codechef.com/users/PLACEHOLDER_CODECHEF_HANDLE">CodeChef [Placeholder]</a> &middot;
    <a href="https://www.geeksforgeeks.org/user/PLACEHOLDER_GFG_HANDLE/">GeeksforGeeks [Placeholder]</a> &middot;
    <a href="https://www.hackerrank.com/profile/PLACEHOLDER_HACKERRANK_HANDLE">HackerRank [Placeholder]</a>
  </sub>
</p>

<br />

<!-- Animated Footer -->
<img src="profile/cards/footer.svg" alt="Someshwaran Arumugam Footer" width="100%" />

</div>

<details>
<summary><strong>Profile Architecture &amp; Local Rendering Guide</strong></summary>

- **Generator:** [`profile/render.py`](profile/render.py) renders all 20 SVG cards into [`profile/cards/`](profile/cards/) using icons from [`profile/icons.json`](profile/icons.json) and embedded subset WOFF2 fonts.
- **Live GitHub Stats:** When `GITHUB_TOKEN` is available (automatically provided in GitHub Actions), `render.py` queries the GitHub GraphQL API (`https://api.github.com/graphql`) for `somesh-a`. Without a token, cards clearly display a `SAMPLE DATA` banner and never fabricate verified statistics.
- **Static Mode:** Run `STATIC=1 python profile/render.py` (or `python profile/render.py --static`) to disable animations; all SVGs also include `@media (prefers-reduced-motion: reduce)`.
- **Automation:** [`.github/workflows/profile-cards.yml`](.github/workflows/profile-cards.yml) refreshes cards daily, on `profile/**` pushes, and via manual `workflow_dispatch`.
- **Updating Placeholders:** Edit the `COMPETITIVE_PROFILES` block in `profile/render.py` and the placeholder links in `README.md` once you have your exact LeetCode, CodeChef, GeeksforGeeks, and HackerRank URLs and verified stats.

</details>
