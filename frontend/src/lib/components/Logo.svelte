<script lang="ts">
  let { size = 24 }: { size?: number } = $props();
</script>

<img src="/favicon.svg" alt="" width={size} height={size} />

<style>
  /* The favicon follows the system theme; its dark variant is the bright one. */
  img {
    display: block;
    color-scheme: dark;
  }
</style>
