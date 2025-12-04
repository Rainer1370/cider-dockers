/* Motor definitions
 *

 */


#define MOVE_COMPLETE	1
#define COUNT_TIMEOUT   100


int numOptics;          assign numOptics to "{P}numoptics.VAL"; monitor numOptics;
int sourceZDirection;   assign sourceZDirection to "{P}sourcezdirection.VAL"; monitor sourceZDirection;

// Optics PV Definitions 
int debugLevel;			assign debugLevel		to "{P}{R}DebugLevel.VAL";				monitor debugLevel;
float currentposition;		assign currentposition		to "{P}{R}position.VAL";             monitor currentposition;
string currentDescription;		assign currentDescription		to "{P}{R}description.VAL";
float currentNAupstream;		assign currentNAupstream		to "{P}{R}NAupstream.VAL";
float currentNAdownstream;		assign currentNAdownstream		to "{P}{R}NAdownstream.VAL";
float currentzoffset;		assign currentzoffset		to "{P}{R}zoffset.VAL";
float currentxoffset;		assign currentxoffset		to "{P}{R}xoffset.VAL";
float currentyoffset;		assign currentyoffset		to "{P}{R}yoffset.VAL";
float currentszoffset;		assign currentszoffset		to "{P}{R}szoffset.VAL";
float currentsxoffset;		assign currentsxoffset		to "{P}{R}sxoffset.VAL";
float currentsyoffset;		assign currentsyoffset		to "{P}{R}syoffset.VAL";
float currentvisxoffset;		assign currentvisxoffset		to "{P}{R}visxoffset.VAL";
float currentvisyoffset;		assign currentvisyoffset		to "{P}{R}visyoffset.VAL";
float currentviszoffset;		assign currentviszoffset		to "{P}{R}viszoffset.VAL";
float currentset;		assign currentset		to "{P}{R}set.VAL";		monitor currentset;

evflag currentPositionMon;		sync currentposition currentPositionMon;
evflag currentsetMon;		sync currentset currentsetMon;





string opticsDescriptionpv = "{P}{R1}description.VAL";
string opticsDescription;		assign opticsDescription		to "{P}{R1}description.VAL";


string opticsNAupstreampv = "{P}{R1}NAupstream.VAL";
float opticsNAupstream;			assign opticsNAupstream			to "{P}{R1}NAupstream.VAL";



string opticsNAdownstreampv =  "{P}{R1}NAdownstream.VAL";
float opticsNAdownstream;		assign opticsNAdownstream		to "{P}{R1}NAdownstream.VAL";



string opticszoffsetpv = "{P}{R1}zoffset.VAL";
float opticszoffset;		assign opticszoffset		to "{P}{R1}zoffset.VAL";

string opticsxoffsetpv = "{P}{R1}xoffset.VAL";
float opticsxoffset;		assign opticsxoffset		to "{P}{R1}xoffset.VAL";


string opticsyoffsetpv = "{P}{R1}yoffset.VAL";
float opticsyoffset;		assign opticsyoffset		to "{P}{R1}yoffset.VAL";


string opticsszoffsetpv ="{P}{R1}szoffset.VAL";
float opticsszoffset;		assign opticsszoffset		to "{P}{R1}szoffset.VAL";



string opticssxoffsetpv = "{P}{R1}sxoffset.VAL";
float opticssxoffset;		assign opticssxoffset		to "{P}{R1}sxoffset.VAL";


string opticssyoffsetpv  = "{P}{R1}syoffset.VAL";
float opticssyoffset;		assign opticssyoffset		to "{P}{R1}syoffset.VAL";


string opticsvisxoffsetpv = "{P}{R1}visxoffset.VAL";
float opticsvisxoffset;			assign opticsvisxoffset			to "{P}{R1}visxoffset.VAL";


string opticsvisyoffsetpv = "{P}{R1}visyoffset.VAL";
float opticsvisyoffset;			assign opticsvisyoffset			to "{P}{R1}visyoffset.VAL";


string opticsviszoffsetpv = "{P}{R1}viszoffset.VAL";
float opticsviszoffset;			assign opticsviszoffset			to "{P}{R1}viszoffset.VAL";


// Motors we need to talk to

float sourcexoffset; 		assign  sourcexoffset 		to "DMC02:A.OFF";
float sourcexdval; 		assign  sourcexdval 		to "DMC02:A.DVAL";
float sourceyoffset; 		assign  sourceyoffset 		to "DMC02:B.OFF";
float sourceydval; 		assign  sourceydval 		to "DMC02:B.DVAL";
float sourcezoffset; 		assign  sourcezoffset 		to "DMC01:C.OFF";
float sourcezdval; 		assign  sourcezdval 		to "DMC01:C.DVAL";
float opticxoffset; 		assign  opticxoffset 		to "DMC02:C.OFF";
float opticxdval; 		assign  opticxdval 		to "DMC02:C.DVAL";
float opticyoffset; 		assign  opticyoffset 		to "DMC02:D.OFF";
float opticydval; 		assign  opticydval 		to "DMC02:D.DVAL";
float opticzoffset; 		assign  opticzoffset 		to "DMC01:D.OFF";
float opticzdval; 		assign  opticzdval 		to "DMC01:D.DVAL";

float sourcexval; 		assign  sourcexval 		to "DMC02:A.VAL";
float sourceyval; 		assign  sourceyval 		to "DMC02:B.VAL";
float sourcezval; 		assign  sourcezval 		to "DMC01:C.VAL";
float opticxval; 		assign  opticxval 		to "DMC02:C.VAL";
float opticyval; 		assign  opticyval 		to "DMC02:D.VAL";
float opticzval; 		assign  opticzval 		to "DMC01:D.VAL";

float cameraangle; 		assign  cameraangle 		to "xrf1:cameraangle.VAL";

float rightcameraxoffset; 		assign  rightcameraxoffset 		to "xrf1:rightcameraxoffset.VAL";
float rightcamerayoffset; 		assign  rightcamerayoffset 		to "xrf1:rightcamerayoffset.VAL";
float rightcamerazoffset; 		assign  rightcamerazoffset 		to "xrf1:rightcamerazoffset.VAL";
float rightcamerax; 		assign  rightcamerax		to "xrf1:rightcamerax.VAL";
float rightcameray; 		assign  rightcameray 		to "xrf1:rightcameray.VAL";
float rightcameraz; 		assign  rightcameraz 		to "xrf1:rightcameraz.VAL";

float rightflipcameraxoffset; 		assign  rightflipcameraxoffset 		to "xrf1:rightflipcameraxoffset.VAL";
float rightflipcamerayoffset; 		assign  rightflipcamerayoffset 		to "xrf1:rightflipcamerayoffset.VAL";
float rightflipcamerazoffset; 		assign  rightflipcamerazoffset 		to "xrf1:rightflipcamerazoffset.VAL";
float rightflipcamerax; 		assign  rightflipcamerax		to "xrf1:rightflipcamerax.VAL";
float rightflipcameray; 		assign  rightflipcameray 		to "xrf1:rightflipcameray.VAL";
float rightflipcameraz; 		assign  rightflipcameraz 		to "xrf1:rightflipcameraz.VAL";

float leftcameraxoffset; 		assign  leftcameraxoffset 		to "xrf1:leftcameraxoffset.VAL";
float leftcamerayoffset; 		assign  leftcamerayoffset 		to "xrf1:leftcamerayoffset.VAL";
float leftcamerazoffset; 		assign  leftcamerazoffset 		to "xrf1:leftcamerazoffset.VAL";
float leftcamerax; 		assign  leftcamerax		to "xrf1:leftcamerax.VAL";
float leftcameray; 		assign  leftcameray 		to "xrf1:leftcameray.VAL";
float leftcameraz; 		assign  leftcameraz 		to "xrf1:leftcameraz.VAL";

float leftflipcameraxoffset; 		assign  leftflipcameraxoffset 		to "xrf1:leftflipcameraxoffset.VAL";
float leftflipcamerayoffset; 		assign  leftflipcamerayoffset 		to "xrf1:leftflipcamerayoffset.VAL";
float leftflipcamerazoffset; 		assign  leftflipcamerazoffset 		to "xrf1:leftflipcamerazoffset.VAL";
float leftflipcamerax; 		assign  leftflipcamerax		to "xrf1:leftflipcamerax.VAL";
float leftflipcameray; 		assign  leftflipcameray 		to "xrf1:leftflipcameray.VAL";
float leftflipcameraz; 		assign  leftflipcameraz 		to "xrf1:leftflipcameraz.VAL";