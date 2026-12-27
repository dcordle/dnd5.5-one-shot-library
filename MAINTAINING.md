# For the owner

## Turn on "nothing merges without me" (once)

Anyone can open a pull request on a public repository, but only people with write access can merge one. These steps add a lock on top, so nobody with write
access can change `main` without your approval either.

1. Open [protect-main.json](https://github.com/dcordle/dnd5.5-one-shot-library/blob/main/.github/protect-main.json) and click the **Download raw file** button (a down arrow, above the file on the right).
2. Open [Settings, Rules, Rulesets](https://github.com/dcordle/dnd5.5-one-shot-library/settings/rules).
3. Click **New ruleset**, then **Import a ruleset**, and pick the file you downloaded.
4. Check that it says **Active** and that **Repository admin** is on the bypass list. Then click **Create** at the bottom.
5. Open [Settings, Collaborators](https://github.com/dcordle/dnd5.5-one-shot-library/settings/access) and check that nobody is listed who shouldn't be able to merge.
6. Open [Settings, Actions, General](https://github.com/dcordle/dnd5.5-one-shot-library/settings/actions). Under **Approval for running fork pull request workflows from contributors**, choose
   **Require approval for all external contributors** and click **Save**. The choice is there only once the repository is public.

## Approve somebody's pull request

1. Open [the pull requests](https://github.com/dcordle/dnd5.5-one-shot-library/pulls) and pick one.
2. Open **Files changed** and read it. If it changes anything in `.github`, be extra careful, because those files run on GitHub in this repository's name.
3. If it says a workflow is waiting for approval, click **Approve and run workflows**, but only after step 2.
4. When the checks are green, click **Review changes**, choose **Approve**, and click **Submit review**.
5. On the **Conversation** tab, click **Merge pull request**, then **Confirm merge**.

GitHub never lets anyone approve their own pull request, and the ones Claude opens for you count as yours. On those, read it, tick the box that lets you
merge without waiting for the requirements, and merge.

## Bring in changes from somebody's fork

A fork is another person's copy. The license lets you use what they publish there, as long as they had the right to it and you keep their name with it.

**The easy way is to ask them for a pull request.** It shows who made what, and they confirm that it is theirs. If they don't send one, open it yourself:

1. Open [the list of forks](https://github.com/dcordle/dnd5.5-one-shot-library/forks) and click the fork. Its address shows the owner's name. The branch is in the menu at the top left of its files.
2. Open [Compare](https://github.com/dcordle/dnd5.5-one-shot-library/compare) and click **compare across forks**.
3. Leave **base repository** as `dcordle/dnd5.5-one-shot-library` and **base** as `main`. Set **head repository** to the fork, and **compare** to the branch.
4. Read the changes. Click **Create pull request**, say in the text whose work it is, and click **Create pull request** again.
5. Check and merge it as in the section above.

**To take only some of the changes,** ask Claude in this project:

> Look at the fork `<owner>/dnd5.5-one-shot-library`, branch `<branch>`. Tell me what is different from ours and what is worth taking. Then make a pull request with only
> `<what you want>`, and keep the original author's name on it.

By hand, in a terminal in your own copy of this repository:

    git fetch https://github.com/<owner>/dnd5.5-one-shot-library.git <branch>
    git log --oneline main..FETCH_HEAD
    git switch -c from-<owner> main
    git cherry-pick -x <commit>
    git push -u origin from-<owner>

`cherry-pick` keeps the original author on each commit. Then open a pull request from the new branch.

**Before you merge a fork's work,** make sure the one-shot is that person's own. The checks look for keys, private details and scripts, and flag well-known names from other
books, but they can't tell who wrote something.
