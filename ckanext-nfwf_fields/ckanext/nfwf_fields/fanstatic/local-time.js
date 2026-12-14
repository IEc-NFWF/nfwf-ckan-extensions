/*
 * Show <time data-nfwf-local-time datetime="..."> elements in the viewer's own
 * time zone, as "11/20/2026 9:13 am EST" -- the same shape the server uses.
 *
 * The server renders the moment in UTC, labelled UTC, as the element's text,
 * so with no JavaScript, or a browser that cannot format it, the cell is still
 * correct.  The original UTC text moves to the tooltip.
 *
 * The datetime attribute must carry an explicit offset (user_admin's
 * user_last_login_utc gives "+00:00"): Date reads a bare "2026-11-20T14:13:00"
 * as local time, which is exactly the error this replaces.
 *
 * Used by the Last Login column on /user.
 */
(function () {
  'use strict';

  function format(date) {
    var parts = {};
    new Intl.DateTimeFormat('en-US', {
      year: 'numeric',
      month: 'numeric',
      day: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
      hour12: true,
      timeZoneName: 'short'
    }).formatToParts(date).forEach(function (part) {
      parts[part.type] = part.value;
    });
    return parts.month + '/' + parts.day + '/' + parts.year + ' ' +
      parts.hour + ':' + parts.minute + ' ' +
      (parts.dayPeriod || '').toLowerCase() + ' ' + parts.timeZoneName;
  }

  function localize() {
    var nodes = document.querySelectorAll('time[data-nfwf-local-time]');
    Array.prototype.forEach.call(nodes, function (node) {
      var date = new Date(node.getAttribute('datetime'));
      if (isNaN(date.getTime())) { return; }
      try {
        var local = format(date);
        node.title = node.textContent.trim();
        node.textContent = local;
      } catch (e) {
        // Leave the server's UTC text in place.
      }
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', localize);
  } else {
    localize();
  }
})();
