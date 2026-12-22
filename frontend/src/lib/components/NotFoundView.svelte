<script lang="ts">
  let { title, message }: { title: string; message: string } = $props();
</script>

<svelte:head><title>{title} · Market Deck</title></svelte:head>

<div>
  <h1>{title}</h1>
  <p class="muted">{message}</p>
  <a class="button primary" href="/">Back to the overview</a>
</div>

<style>
  div {
    display: grid;
    justify-items: start;
    gap: 16px;
    padding: 12svh 0;
  }

  h1 {
    font-size: clamp(30px, 4vw, 44px);
  }

  p {
    max-width: 56ch;
    font-size: 16px;
  }
</style>
