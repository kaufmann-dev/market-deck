<script lang="ts">
  import type { NewsItem } from "../api/types";
  import { timeAgo } from "../format";
  import { resource } from "../stores/resource.svelte";

  let { symbol }: { symbol: string } = $props();

  const news = $derived(
    resource<{ news: NewsItem[] }>(`/api/stocks/${encodeURIComponent(symbol)}/news`),
  );
</script>

{#if news.data?.news.length}
  <section aria-labelledby="news-title">
    <h2 class="section-title" id="news-title">News</h2>
    <div class="grid">
      {#each news.data.news as item (item.link)}
        <a class="panel" href={item.link} target="_blank" rel="noopener noreferrer">
          {#if item.thumbnail}
            <img src={item.thumbnail} alt="" loading="lazy" referrerpolicy="no-referrer" />
          {/if}
          <div>
            <b>{item.title}</b>
            <span class="muted">
              {item.publisher}{item.publishedAt ? `, ${timeAgo(item.publishedAt)}` : ""}
            </span>
          </div>
        </a>
      {/each}
    </div>
  </section>
{:else if news.error}
  <p class="notice">News could not be loaded: {news.error.message}</p>
{/if}

<style>
  h2 {
    margin: 12px 0 16px;
  }

  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(min(100%, 340px), 1fr));
    gap: 16px;
  }

  a {
    display: flex;
    gap: 16px;
    padding: 14px;
  }

  a:hover {
    border-color: var(--line-strong);
  }

  a:hover b {
    color: var(--mint);
  }

  img {
    flex: none;
    width: 88px;
    height: 88px;
    object-fit: cover;
  }

  a div {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  b {
    display: -webkit-box;
    overflow: hidden;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 3;
    line-clamp: 3;
    font-weight: 600;
    line-height: 1.4;
  }

  span {
    margin-top: auto;
    font-size: 12.5px;
  }
</style>
