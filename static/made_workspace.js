// The tiles of made here's workspace: a grid of squares to colour, written into the
// hidden field the form sends. The palette and the size come from the grid's data-
// attributes. (Two scripts in made_workspace.html until audit-fixes-2, which moved every
// script of the hearth into a file of its own, so its pages may refuse any script written
// inline.) One of two grids is on the page:
//   * squares: a fixed size (data-size), drawn by pointer, with fill and erase;
//   * tiles: a size chosen from #tiles-size, each square clicked on and off.
(() => {
  const grid = document.getElementById("tiles-grid");
  const field = document.getElementById("tiles-field");
  if (!grid || !field || !grid.dataset.palette) return;
  const palette = JSON.parse(grid.dataset.palette);

  const squaresGrid = () => {
    const n = Number(grid.dataset.size);
    const cells = Array(n * n).fill(".");
    const squares = [];
    const chosen = () => document.querySelector('#tiles-palette input:checked').value;
    const tool = () => document.querySelector('#tiles-tools input:checked').value;
    const write = () => {
      const rows = [];
      for (let y = 0; y < n; y++) rows.push(cells.slice(y * n, y * n + n).join(""));
      field.value = rows.join("\n");
    };
    const paint = (i, value) => {
      cells[i] = value;
      squares[i].style.background = value === "." ? "#fff" : palette[value];
    };
    const fill = (start, value) => {
      const from = cells[start];
      if (from === value) return;
      const stack = [start];
      while (stack.length) {
        const i = stack.pop();
        if (cells[i] !== from) continue;
        paint(i, value);
        const x = i % n, y = Math.floor(i / n);
        if (x > 0) stack.push(i - 1);
        if (x < n - 1) stack.push(i + 1);
        if (y > 0) stack.push(i - n);
        if (y < n - 1) stack.push(i + n);
      }
    };
    const act = i => {
      if (tool() === "fill") fill(i, chosen());
      else paint(i, tool() === "erase" ? "." : chosen());
      write();
    };
    let down = false;
    for (let i = 0; i < n * n; i++) {
      const square = document.createElement("div");
      square.dataset.i = i;
      square.style.cssText = "background: #fff; outline: 1px solid #f1ede6";
      squares.push(square);
      grid.appendChild(square);
    }
    const under = event => {
      const found = document.elementFromPoint(event.clientX, event.clientY);
      return found && found.parentNode === grid ? Number(found.dataset.i) : null;
    };
    grid.addEventListener("pointerdown", event => {
      const i = under(event);
      if (i === null) return;
      down = tool() !== "fill";
      act(i);
      event.preventDefault();
    });
    grid.addEventListener("pointermove", event => {
      if (!down) return;
      const i = under(event);
      if (i !== null) act(i);
    });
    window.addEventListener("pointerup", () => { down = false; });
    document.getElementById("tiles-clear").addEventListener("click", () => {
      for (let i = 0; i < n * n; i++) paint(i, ".");
      write();
    });
    write();
  };

  const tilesGrid = () => {
    const size = document.getElementById("tiles-size");
    let cells = [];
    const write = () => {
      const n = Number(size.value);
      const rows = [];
      for (let y = 0; y < n; y++) rows.push(cells.slice(y * n, y * n + n).join(" "));
      field.value = rows.join("\n");
    };
    const draw = () => {
      const n = Number(size.value);
      cells = Array(n * n).fill(".");
      grid.innerHTML = "";
      grid.style.display = "grid";
      grid.style.gridTemplateColumns = `repeat(${n}, 20px)`;
      grid.style.gap = "2px";
      for (let i = 0; i < n * n; i++) {
        const square = document.createElement("button");
        square.type = "button";
        square.setAttribute("aria-label", "square " + (i + 1));
        square.style.cssText = "width: 20px; height: 20px; padding: 0; border: 1px solid #ccc; background: #fff";
        square.addEventListener("click", () => {
          const chosen = document.querySelector('#tiles-palette input:checked').value;
          cells[i] = cells[i] === chosen ? "." : chosen;
          square.style.background = cells[i] === "." ? "#fff" : palette[cells[i]];
          write();
        });
        grid.appendChild(square);
      }
      write();
    };
    size.addEventListener("change", draw);
    draw();
  };

  if (grid.dataset.size) squaresGrid();
  else if (document.getElementById("tiles-size")) tilesGrid();
})();
