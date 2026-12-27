# stable.ps1 <out.mp3> <seconds> <seed> <prompt>: one Stable Audio 3.0 generation (8 credits). The key goes to curl through stdin and is never printed
param($Out,$Sec,$Seed,$Prompt)
$k=[Environment]::GetEnvironmentVariable('STABILITY_API_KEY','User');if(-not $k){'no key';exit 1}
$auth="Authorization: Bearer $k"
$j=$auth | curl.exe -s -m 90 -H '@-' -H 'Accept: application/json' --form-string "prompt=$Prompt" --form-string "duration=$Sec" --form-string "seed=$Seed" --form-string 'output_format=mp3' 'https://api.stability.ai/v2beta/audio/stable-audio/text-to-audio'
$r=$j | ConvertFrom-Json
if($r.errors -or -not $r.id){"error: $j";exit 1}
"started $($r.id)"
for($i=0;$i -lt 60;$i++){Start-Sleep 5;$c=$auth | curl.exe -s -m 60 -H '@-' -H 'Accept: audio/*' -o "$Out.part" -w '%{http_code}' "https://api.stability.ai/v2beta/audio/results/$($r.id)"
 if($c -eq '202'){continue};if($c -eq '200'){Move-Item -Force "$Out.part" $Out;"saved $((Get-Item $Out).Length) bytes"}else{"failed $c"; Get-Content "$Out.part" -TotalCount 5};break}
