// A line in the chronicle names one letter: /rooms/<room>#<its stem>. Arriving that
// way opens that letter, and the month it is folded in, and brings it into view, on
// arrival and on any later change of the hash, so a second click on a second line works
// as the first did. (In letters.html until audit-fixes-2, which moved every script of
// the hearth into a file of its own, so its pages may refuse any script written inline.)
(() => {
  const open = () => {
    const wanted = decodeURIComponent(location.hash.slice(1));
    const letter = wanted && document.getElementById(wanted);
    if (!letter || letter.tagName !== "DETAILS") return;
    for (let fold = letter; fold; fold = fold.parentElement.closest("details")) {
      fold.open = true;
    }
    letter.scrollIntoView();
  };
  open();
  window.addEventListener("hashchange", open);
})();
