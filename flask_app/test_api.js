const http = require('http');

http.get('http://127.0.0.1:3000/api/saavn/playlists/top?lang=hindi', (res) => {
  let data = '';
  res.on('data', (chunk) => { data += chunk; });
  res.on('end', () => {
    try {
      const json = JSON.parse(data);
      console.log('SUCCESS:', json.success);
      if (json.data && json.data.results) {
        console.log('COUNT:', json.data.results.length);
        if (json.data.results.length > 0) console.log('FIRST:', json.data.results[0].name);
      }
    } catch (e) {
      console.error(e.message);
    }
  });
}).on("error", (err) => {
  console.log("Error: " + err.message);
});
