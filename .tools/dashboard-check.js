

    const $ = id => document.getElementById(id);
    let toastTimer;

    function toast(message, error = false) {
      const element = $('toast');
      element.textContent = message;
      element.classList.toggle('error', error);
      element.style.display = 'block';
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => { element.style.display = 'none'; }, 3400);
    }

    async function request(path, options = {}) {
      const response = await fetch(path, {
        ...options,
        headers: { 'Content-Type': 'application/json', ...(options.headers || {}) }
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
      return data;
    }

    function make(tag, className, text) {
      const element = document.createElement(tag);
      if (className) element.className = className;
      if (text !== undefined) element.textContent = text;
      return element;
    }

    function selectedRepo() {
      return $('search-repo').value;
    }

    function render(state) {
      $('metric-repos').textContent = state.repositories.length;
      const readyTools = [state.indexer_available, state.sqry_available].filter(Boolean).length;
      $('metric-indexer').textContent = readyTools === 2 ? '2 available' : readyTools === 1 ? '1 available' : 'Unavailable';
      $('metric-indexer').style.color = readyTools ? 'var(--accent)' : 'var(--red)';
      $('state-cbm').textContent = state.indexer_available ? 'AVAILABLE' : 'NOT FOUND';
      $('state-cbm').className = `state ${state.indexer_available ? 'local' : ''}`;
      $('state-sqry').textContent = state.sqry_available ? 'AVAILABLE' : 'NOT FOUND';
      $('state-sqry').className = `state ${state.sqry_available ? 'local' : ''}`;
      $('metric-active').textContent = state.jobs.filter(job => job.state === 'running').length;
      $('server-state').textContent = 'Local workspace ready';
      $('repo-caption').textContent = state.git_available ? 'Git connected' : 'Git not found';

      const list = $('repo-list');
      list.replaceChildren();
      $('repo-empty').hidden = state.repositories.length > 0;
      for (const repo of state.repositories) {
        const row = make('div', 'repo');
        const info = make('div');
        const activeJob = state.jobs.find(job => job.repository === repo.name && job.state === 'running');
        const job = activeJob || repo.last_job;
        info.append(make('div', 'repo-name', repo.name), make('div', 'repo-path', repo.path));
        let statusText = 'Added. Build the content index to search code and docs.';
        if (!repo.available) statusText = 'Checkout path missing';
        else if (job) {
          const label = job.engine === 'sqry' ? 'Symbol index' : 'Content index';
          statusText = job.state === 'succeeded' ? `${label} ready` : job.state === 'failed' ? `${label} failed; see activity below` : `${label} is running...`;
        }
        info.append(make('div', `repo-status ${job?.state === 'succeeded' ? 'ok' : ''}`, statusText));

        const actions = make('div', 'repo-actions');
        const contentIndex = make('button', 'small-button', activeJob?.engine === 'Codebase Memory' ? 'Indexing...' : 'Index content');
        contentIndex.disabled = !state.indexer_available || !repo.available || Boolean(activeJob);
        contentIndex.title = 'Index code, docs, tests, and other repository files with Codebase Memory';
        contentIndex.addEventListener('click', () => startIndex(repo.name));

        const symbolIndex = make('button', 'small-button', activeJob?.engine === 'sqry' ? 'Indexing...' : 'Index symbols');
        symbolIndex.disabled = !state.sqry_available || !repo.available || Boolean(activeJob);
        symbolIndex.title = "Build sqry's local symbol and relationship graph";
        symbolIndex.addEventListener('click', () => startStructuralIndex(repo.name));

        const overview = make('button', 'small-button', 'View overview');
        overview.disabled = !state.indexer_available || !repo.available;
        overview.addEventListener('click', () => showArchitecture(repo.name));
        actions.append(contentIndex, symbolIndex, overview);
        row.append(info, actions);
        list.append(row);
      }

      const select = $('search-repo');
      const previous = select.value;
      select.replaceChildren();
      if (!state.repositories.length) {
        select.append(new Option('No repository', ''));
      } else {
        for (const repo of state.repositories) select.append(new Option(repo.name, repo.name));
        if (state.repositories.some(repo => repo.name === previous)) select.value = previous;
      }

      const logs = state.jobs.slice().reverse().map(job => {
        const engine = job.engine ? ` - ${job.engine === 'sqry' ? 'symbols' : 'content'}` : '';
        return `[${job.state}] ${job.repository}${engine} - ${job.id}\n${job.output || ''}`;
      }).join('\n\n');
      $('job-log').textContent = logs || 'No indexing jobs yet.';
    }

    async function refresh() {
      try {
        render(await request('/api/state'));
      } catch (error) {
        $('server-state').textContent = 'Server connection lost';
        toast(error.message, true);
      }
    }

    async function startIndex(name) {
      try {
        await request(`/api/repositories/${encodeURIComponent(name)}/index`, { method: 'POST', body: '{}' });
        toast(`Content indexing started for ${name}`);
        await refresh();
      } catch (error) {
        toast(error.message, true);
      }
    }

    async function startStructuralIndex(name) {
      try {
        await request(`/api/repositories/${encodeURIComponent(name)}/structural-index`, { method: 'POST', body: '{}' });
        toast(`Symbol indexing started for ${name}`);
        await refresh();
      } catch (error) {
        toast(error.message, true);
      }
    }

    function formatSearchResult(data) {
      if (data.mode === 'structural') return data.result || 'No matching symbols found.';
      let payload;
      try {
        payload = JSON.parse(data.result);
      } catch {
        return data.result || 'No results found.';
      }
      const table = data.mode === 'semantic' ? payload.semantic : payload;
      const columns = table?.cols || [];
      const rows = table?.rows || [];
      if (!rows.length) return 'No matches found. Try a shorter phrase or an exact symbol name.';
      const matches = rows.map((row, index) => {
        const item = Array.isArray(row) ? Object.fromEntries(columns.map((column, i) => [column, row[i]])) : row;
        const title = item.qn || item.name || item.file || `Match ${index + 1}`;
        const location = item.file || item.path || '';
        const lines = item.lines || item.line;
        return `${index + 1}. ${title}\n   ${location}${lines ? ` : line ${lines}` : ''}`;
      });
      const total = data.mode === 'semantic' ? payload.semantic_total : payload.total;
      const more = data.mode === 'semantic' ? payload.semantic_has_more : payload.has_more;
      const heading = data.mode === 'semantic' ? 'Semantic candidates' : 'Keyword matches';
      const footer = more ? `\nShowing ${rows.length} results. More matches are available.` : `\n${rows.length} results.`;
      return `${heading}\n\n${matches.join('\n\n')}${footer}${total ? ` (at least ${total} total)` : ''}`;
    }

    async function search(event) {
      event.preventDefault();
      const result = $('search-result');
      result.style.display = 'block';
      result.textContent = 'Searching this repository locally...';
      try {
        const data = await request('/api/search', {
          method: 'POST',
          body: JSON.stringify({ name: selectedRepo(), query: $('search-query').value, mode: $('search-mode').value })
        });
        result.textContent = formatSearchResult(data);
      } catch (error) {
        result.textContent = error.message;
        toast(error.message, true);
      }
    }

    function updateSearchHelp() {
      const help = {
        keyword: {
          placeholder: 'Function name, error text, or a few keywords',
          text: 'Recommended first search. Finds exact words and symbol names across the indexed repository.'
        },
        semantic: {
          placeholder: 'Describe what the code should do',
          text: 'Experimental. Search by meaning, then verify every result in source; current fixture results are weaker than keyword search.'
        },
        structural: {
          placeholder: 'kind:method AND name:include_router AND lang:python',
          text: 'Find symbol definitions and relationships. Build the symbol index first, then try: kind:method AND name:include_router AND lang:python'
        }
      }[$('search-mode').value];
      $('search-query').placeholder = help.placeholder;
      $('search-hint').textContent = help.text;
    }

    async function showArchitecture(name = selectedRepo()) {
      if (!name) {
        toast('Add a repository first.', true);
        return;
      }
      const result = $('architecture-result');
      result.style.display = 'block';
      result.textContent = 'Reading repository overview...';
      try {
        const data = await request('/api/architecture', { method: 'POST', body: JSON.stringify({ name }) });
        result.textContent = data.result || 'No overview data returned.';
        $('architecture-hint').textContent = `Overview for ${name}`;
      } catch (error) {
        result.textContent = error.message;
        toast(error.message, true);
      }
    }

    $('add-open').addEventListener('click', () => $('add-dialog').showModal());
    $('add-cancel').addEventListener('click', () => $('add-dialog').close());
    $('search-form').addEventListener('submit', search);
    $('search-mode').addEventListener('change', updateSearchHelp);
    $('architecture-button').addEventListener('click', () => showArchitecture());
    $('add-form').addEventListener('submit', async event => {
      event.preventDefault();
      const button = event.submitter;
      button.disabled = true;
      try {
        const data = await request('/api/repositories', {
          method: 'POST',
          body: JSON.stringify({ name: $('repo-name').value.trim(), path: $('repo-path').value.trim() })
        });
        $('add-dialog').close();
        $('add-form').reset();
        toast(`Added ${data.name}`);
        await refresh();
      } catch (error) {
        toast(error.message, true);
      } finally {
        button.disabled = false;
      }
    });

    updateSearchHelp();
    refresh();
    setInterval(refresh, 2500);
  