/* Static invitation routing. No install detection, automatic redirects or requests. */
(function () {
  'use strict';
  function invitationFromSearch(search) {
    const values = new URLSearchParams(search).getAll('match');
    if (values.length !== 1 || !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(values[0])) return null;
    const id = values[0].toLowerCase();
    return { id: id, code: id.slice(0, 4).toUpperCase(), appURL: 'watchmyscore://join?match=' + encodeURIComponent(id) };
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = { invitationFromSearch };
  if (typeof document === 'undefined') return;
  const invitation = invitationFromSearch(window.location.search);
  const title = document.getElementById('invitation-title');
  const message = document.getElementById('invitation-message');
  const open = document.getElementById('open-match');
  if (invitation) {
    title.textContent = 'Follow Match ' + invitation.code;
    open.href = invitation.appURL;
    open.hidden = false;
    open.addEventListener('click', function () {
      message.textContent = 'If the app does not open, install WatchMyScore, then scan the match QR code again.';
    });
  } else {
    title.textContent = 'This match invitation is invalid';
    message.textContent = 'Ask the player to show a new QR code. You can also install WatchMyScore and browse nearby matches.';
  }
})();
