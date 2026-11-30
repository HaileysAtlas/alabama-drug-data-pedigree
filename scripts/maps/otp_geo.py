import pandas as pd
rows=[["Shelby County Treatment Center","750 Highway 31 S","Alabaster","35007","750 US HWY 31, ALABASTER, AL, 35007",-86.784942983048,33.210856396902,"Shelby","01117","Address"],
["TTC, LLC","4204 Edmonton Dr","Bessemer","35022","4204 EDMONDTON DR, BESSEMER, AL, 35022",-86.941046582159,33.368733932976,"Jefferson","01073","Address"],
["Metro Treatment of Alabama LP","5605 Clifford Cir","Birmingham","35210","5605 CLIFFORD CIR, BIRMINGHAM, AL, 35210",-86.632812664564,33.582055046259,"Jefferson","01073","Address"],
["Metro Treatment of Alabama, LP","2500 4th Ave S","Birmingham","35233","2500 4TH AVE S, BIRMINGHAM, AL, 35233",-86.795131299085,33.512427149292,"Jefferson","01073","Address"],
["TTC, LLC","1912 Commerce Avenue Northwest","Cullman","35055","1912 COMMERCE ST, CULLMAN, AL, 35055",-86.875944197773,34.206814043069,"Cullman","01043","Address (street name differs: Commerce St)"],
["Treatment Centers Inc","1121 Gardner St","Gadsden","35901","1121 GARDNER ST, GADSDEN, AL, 35901",-86.017453104063,34.020869973351,"Etowah","01055","Address"],
["BHG Grand Bay Treatment Center","12271 Interchange Drive","Grand Bay","36541","12271 INTERCHANGE DR, GRAND BAY, AL, 36541",-88.332383658276,30.500111230075,"Mobile","01097","Address"],
["BHG LXIX, LLC","4040 Independence Dr NW","Huntsville","35816","4040 INDEPENDENCE DR NW, HUNTSVILLE, AL, 35816",-86.629395325008,34.737917747898,"Madison","01089","Address"],
["Metro Treatment of Alabama LP","2227 Drake Ave SW, Ste 19","Huntsville","35805","2227 DRAKE AVE SW, HUNTSVILLE, AL, 35805",-86.602093502796,34.700707137807,"Madison","01089","Address"],
["Walker Recovery Center","2195 N Airport Rd","Jasper","35504","2195 N AIRPORT RD, JASPER, AL, 35504",-87.266714755679,33.868296227582,"Walker","01127","Address"],
["ECD Program, Inc","808 Downtowner Loop W","Mobile","36609","808 DOWNTOWNER LOOP W, MOBILE, AL, 36609",-88.144505091372,30.672350216069,"Mobile","01097","Address"],
["Metro Treatment of Alabama LP","6001 E Shirley Ln","Montgomery","36117","6001 E SHIRLEY LN, MONTGOMERY, AL, 36117",-86.204678972071,32.366256322322,"Montgomery","01101","Address"],
["MedMark Treatment Centers of Alabama","9283 W US 84","Newton","36352","No address match; Newton town internal point (TIGERweb place 0154480)",-85.5883068,31.3412288,"Dale","01045","Place (town) — author to confirm"],
["MedMark Treatment Centers of Alabama","118 E Choccolocco St","Oxford","36203","118 CHOCCOLOCCO ST, OXFORD, AL, 36203",-85.83366591614,33.615039101379,"Calhoun","01015","Address"],
["Treatment Centers Inc","3430 N Jackson Hwy","Sheffield","35660","3430 N JACKSON HWY, SHEFFIELD, AL, 35660",-87.676238043846,34.766487057805,"Colbert","01033","Address"],
["BHG LXX, LLC","196 County Road 85","Stevenson","35772","196 CO RD 85, STEVENSON, AL, 35772",-85.811100760529,34.872731381383,"Jackson","01071","Address"],
["TTC, LLC","1001 Mimosa Park Rd","Tuscaloosa","35405","1001 MIMOSA PARK RD, TUSCALOOSA, AL, 35405",-87.55699055872,33.155202424585,"Tuscaloosa","01125","Address"]]
d=pd.DataFrame(rows,columns=["Facility","Address","City","ZIP","Matched address (Census Geocoder)","Longitude","Latitude","County (geocoded)","County GEOID","Match type"])
import sys; sys.path.insert(0,'scripts')
script={"Alabaster": "Shelby", "Bessemer": "Jefferson", "Birmingham": "Jefferson", "Cullman": "Cullman","Gadsden": "Etowah", "Grand Bay": "Mobile", "Huntsville": "Madison", "Jasper": "Walker","Mobile": "Mobile", "Montgomery": "Montgomery", "Newton": "Dale", "Oxford": "Calhoun","Sheffield": "Colbert", "Stevenson": "Jackson", "Tuscaloosa": "Tuscaloosa"}
d["County in script (city→county)"]=d.City.map(script)
d["Agrees"]=d["County (geocoded)"]==d["County in script (city→county)"]
d.insert(0,"#",range(1,18))
d.to_csv("OTP_Geocoded.csv",index=False); print(d[["City","County (geocoded)","Agrees"]].to_string()); print(d.Agrees.all(), d["County (geocoded)"].nunique())
