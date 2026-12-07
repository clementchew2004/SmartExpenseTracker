/** Pages where the chat bubble shows (your choice): only Insights, the page about
 * how you're doing. */
export function showsChatBubble(pathname: string): boolean {
  return pathname === '/insights'
}
