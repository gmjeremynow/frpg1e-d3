T=tools/line_walls.py
python3 $T maps/fane1.jpg walls/walls_fane1.json /tmp/q1.jpg --rect 280,120,2720,2780 --cutdoor 700,1500,760,1650,secret --cutdoor 2240,1500,2300,1650,secret "$@" &
python3 $T maps/fane2.jpg walls/walls_fane2.json /tmp/q2.jpg --rect 400,410,2290,2290 &
python3 $T maps/fane3.jpg walls/walls_fane3.json /tmp/q3.jpg --rect 700,705,1995,1990 &
python3 $T maps/fane4.jpg walls/walls_fane4.json /tmp/q4.jpg --rect 855,855,1845,1840 &
python3 $T maps/fane5.jpg walls/walls_fane5.json /tmp/q5.jpg --rect 1005,1005,1700,1695 --cut 1500,1180,1560,1290 --cut 1430,1230,1490,1330 --cut 1380,1405,1470,1440 --cutdoor 1330,1520,1370,1630,secret --cutdoor 1482,1520,1520,1630,secret &
true
wait
