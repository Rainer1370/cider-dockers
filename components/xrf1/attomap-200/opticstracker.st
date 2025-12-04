program opticstracker("P=xrf1:,R =currentoptic:, R1=optic1:,R2=optic2:,R3=optic3:,R4=optic4:,R5=optic5:")

%% #include <string.h>
%% #include <stdio.h>
%% #include <math.h>
%% #include <stdarg.h>
%% #include <unistd.h>


float moveto = 1.0;


#include <seq_release.h>
option +r;

#include "Optics.h"
/* Define escaped C functions at the end of the file */
%% static void printMessage(const char* pformat, ...);

ss opticstracker{

	state init {
		when () {

			if (debugLevel>0){
				printMessage("ss InclineMove: state init\n");
				printMessage("numOptics: %i\n", numOptics);
		}


		//sprintf(configMessage, "IOC Reboot");
		//pvPut(configMessage);
		efClear(currentPositionMon);
		efClear(currentsetMon);

		} state monitoropticsInputs
	}

	state monitoropticsInputs {
		entry {
			if (debugLevel>0){
				printMessage("ss OpticTracker: state monitorInputs\n");
				printMessage("test the event flag update %f \n",currentset);
				printMessage("test the event flag set %f \n",currentposition);
			}
		}

		when( efTestAndClear(currentPositionMon)){
		} state setPosition
		
		when( efTestAndClear(currentsetMon)){
		} state updatePosition


	}

	state setPosition {
		entry {
			if (debugLevel>0){
				printMessage("ss set position: Moving to new optic\n");
			}
		}
		//Set Update the current optics offset and drive to them ;
		when(){
			float angle;
			pvGet(cameraangle);
			angle =  3.14159 * cameraangle / 180.0 ;
			//pvGet(currentposition);
			//pvGet(optics1Description);
			if (currentposition == 0){
				moveto =0.0;
				}
			else{
				moveto = 1.0;
				}
			if ((currentposition >= 1) && (currentposition <= numOptics)){
				//Copy optic 1 values to current
				
				sprintf(opticsDescriptionpv, "xrf1:optic%i:description.VAL",(int)currentposition);
				pvAssign(opticsDescription,opticsDescriptionpv);
				pvGet(opticsDescription);
				strcpy(currentDescription,opticsDescription);
				pvPut(currentDescription);

				sprintf(opticsNAupstreampv, "xrf1:optic%i:NAupstream.VAL",(int)currentposition);
				pvAssign(opticsNAupstream,opticsNAupstreampv);
				pvGet(opticsNAupstream);
				currentNAupstream= opticsNAupstream;
				pvPut(currentNAupstream);

				sprintf(opticsNAdownstreampv, "xrf1:optic%i:NAdownstream.VAL",(int)currentposition);
				pvAssign(opticsNAdownstream,opticsNAdownstreampv);
				pvGet(opticsNAdownstream);
				currentNAdownstream= opticsNAdownstream;
				pvPut(currentNAdownstream);

				sprintf(opticszoffsetpv, "xrf1:optic%i:zoffset.VAL",(int)currentposition);
				pvAssign(opticszoffset,opticszoffsetpv);
				pvGet(opticszoffset);
				currentzoffset= opticszoffset;
				pvPut(currentzoffset);

				sprintf(opticsxoffsetpv, "xrf1:optic%i:xoffset.VAL",(int)currentposition);
				pvAssign(opticsxoffset,opticsxoffsetpv);
				pvGet(opticsxoffset);
				currentxoffset= opticsxoffset;
				pvPut(currentxoffset);

				sprintf(opticsyoffsetpv, "xrf1:optic%i:yoffset.VAL",(int)currentposition);
				pvAssign(opticsyoffset,opticsyoffsetpv);
				pvGet(opticsyoffset);
				currentyoffset= opticsyoffset;
				pvPut(currentyoffset);

				sprintf(opticsszoffsetpv, "xrf1:optic%i:szoffset.VAL",(int)currentposition);
				pvAssign(opticsszoffset,opticsszoffsetpv);
				pvGet(opticsszoffset);
				currentszoffset= opticsszoffset;
				pvPut(currentszoffset);

				sprintf(opticssxoffsetpv, "xrf1:optic%i:sxoffset.VAL",(int)currentposition);
				pvAssign(opticssxoffset,opticssxoffsetpv);
				pvGet(opticssxoffset);
				currentsxoffset= opticssxoffset;
				pvPut(currentsxoffset);

				sprintf(opticssyoffsetpv, "xrf1:optic%i:syoffset.VAL",(int)currentposition);
				pvAssign(opticssyoffset,opticssyoffsetpv);
				pvGet(opticssyoffset);
				currentsyoffset= opticssyoffset;
				pvPut(currentsyoffset);

				sprintf(opticsvisxoffsetpv, "xrf1:optic%i:visxoffset.VAL",(int)currentposition);
				pvAssign(opticsvisxoffset,opticsvisxoffsetpv);
				pvGet(opticsvisxoffset);
				currentvisxoffset= opticsvisxoffset;
				pvPut(currentvisxoffset);

				sprintf(opticsvisyoffsetpv, "xrf1:optic%i:visyoffset.VAL",(int)currentposition);
				pvAssign(opticsvisyoffset,opticsvisyoffsetpv);
				pvGet(opticsvisyoffset);
				currentvisyoffset= opticsvisyoffset;
				pvPut(currentvisyoffset);

				sprintf(opticsviszoffsetpv, "xrf1:optic%i:viszoffset.VAL",(int)currentposition);
				pvAssign(opticsviszoffset,opticsviszoffsetpv);
				pvGet(opticsviszoffset);
				currentviszoffset= opticsviszoffset;
				pvPut(currentviszoffset);

			}
			
			sourcexoffset = currentsxoffset;
			pvPut(sourcexoffset);
			sourceyoffset = currentsyoffset;
			pvPut(sourceyoffset);
			sourcezoffset = sourceZDirection * currentszoffset; //  from -1 to 1 :5-5-20 updated because absolute encoder strip scheme was changed so posative is away from motore aka down
			pvPut(sourcezoffset);
			opticxoffset = currentxoffset;   // -1 because optics x limit switches are backwards
			pvPut(opticxoffset);
			opticyoffset = -1*currentyoffset; // from 1 to -1 : 5-12-20 updated because motor home direction set to home out.
			pvPut(opticyoffset);
			opticzoffset = -1*currentzoffset;// from -1 to 1 : 5-5-20 updated because absolute encoder strip scheme was changed so posative is away from motore aka down
			pvPut(opticzoffset);

			pvGet(rightcameraxoffset);
			rightcamerax =   rightcameraxoffset + currentxoffset +currentvisxoffset;
			pvPut(rightcamerax); 
			pvGet(rightcamerayoffset);
			rightcameray =   -1*(rightcamerayoffset - currentyoffset/(cos(angle)) +currentvisyoffset);//adjsuted 5-16-22 becasue offset was wrong sign
			pvPut(rightcameray);
			pvGet(rightcamerazoffset);
			rightcameraz =   -1*(-1* rightcameray *tan(angle) + rightcamerazoffset + currentviszoffset+ currentzoffset);
			pvPut(rightcameraz);
			
			//angle =  3.14159 * (cameraangle+40) / 180.0 ;
			angle =  3.14159 * (cameraangle) / 180.0 ;
			pvGet(rightflipcameraxoffset);
			rightflipcamerax =   rightflipcameraxoffset + currentxoffset +currentvisxoffset;
			pvPut(rightflipcamerax); 
			pvGet(rightflipcamerayoffset);
			rightflipcameray =   rightflipcamerayoffset - currentyoffset/(cos(angle)) +currentvisyoffset;
			pvPut(rightflipcameray);
			pvGet(rightflipcamerazoffset);
			rightflipcameraz =   -1* rightflipcameray *tan(angle) + rightflipcamerazoffset + currentviszoffset;
			//rightflipcameraz =   -1* rightflipcameray *tan(angle) + rightflipcamerazoffset -  + currentviszoffset; // optics shift offset calc
			//rightflipcameraz  = rightflipcameraz  - rightflipcameray*(sin(angle) - cos(angle)*tan(30*3.14159/180));  //adjust for 70 degree motion wisth 30 degree axis
			//rightflipcameraz =    rightflipcamerazoffset + currentviszoffset;
			pvPut(rightflipcameraz);


			angle =  3.14159 * (cameraangle) / 180.0 ;

			pvGet(leftcameraxoffset);
			leftcamerax =   leftcameraxoffset + currentxoffset +currentvisxoffset;
			pvPut(leftcamerax); 
			pvGet(leftcamerayoffset);
			leftcameray =  -( leftcamerayoffset - currentyoffset/(cos(angle)) +currentvisyoffset); //adjsuted 5-16-22 becasue offset was wrong sign
			pvPut(leftcameray);
			pvGet(leftcamerazoffset);
			leftcameraz =   -1*(-1* leftcameray *tan(angle) + leftcamerazoffset + currentviszoffset+ currentzoffset);
			pvPut(leftcameraz);
			
			//angle =  3.14159 * (cameraangle + 40 ) / 180.0 ;
			angle =  3.14159 * (cameraangle  ) / 180.0 ;
			pvGet(leftflipcameraxoffset);
			leftflipcamerax =   leftflipcameraxoffset + currentxoffset +currentvisxoffset;
			pvPut(leftflipcamerax); 
			pvGet(leftflipcamerayoffset);
			leftflipcameray =   leftflipcamerayoffset - currentyoffset/(cos(angle)) +currentvisyoffset;
			pvPut(leftflipcameray);
			pvGet(leftflipcamerazoffset);
			leftflipcameraz =   -1* leftflipcameray *tan(angle) + leftflipcamerazoffset + currentviszoffset;
			//leftflipcameraz  = leftflipcameraz  - leftflipcameray*(sin(angle) - cos(angle)*tan(30*3.14159/180));  //adjust for 70 degree motion wisth 30 degree axis
			//leftflipcameraz =    leftflipcamerazoffset + currentviszoffset;
			pvPut(leftflipcameraz);

			

			if (moveto ==1.0){
				sourcexval  = 0;
				sourceyval  = 0;
				sourcezval  = 0;
				pvPut(sourcexval);
				pvPut(sourceyval);
				pvPut(sourcezval);
				opticxval  = 0;
				opticyval  = 0;
				opticzval  = 0;
				pvPut(opticxval);
				pvPut(opticyval);
				pvPut(opticzval);
			}

			// Move the motrs to 0

			
			
		} state monitoropticsInputs
		
	}
	
	state updatePosition {
		entry {
			if (debugLevel>0){
				printMessage("ss Updating an optics offsets: state moveInclineY\n");
			}
		}

		//Set Update the current optics offset and drive to them ;
		when(){
			
			//pvGet(currentset);

			// Compute the current offset 

			printMessage("ss Updating an optics offsets: current set:%i \n" ,(int)currentset );


			if ((currentset >= 1) && (currentset <= numOptics)){
				//Copy optic 1 values to current
				pvGet(opticzdval);
				sprintf(opticszoffsetpv, "xrf1:optic%i:zoffset.VAL",(int)currentset);
				printMessage(opticszoffsetpv);
				pvAssign(opticszoffset,opticszoffsetpv);
				opticszoffset = opticzdval;
				pvPut(opticszoffset);

				sprintf(opticsxoffsetpv, "xrf1:optic%i:xoffset.VAL",(int)currentset);
				pvAssign(opticsxoffset,opticsxoffsetpv);
				pvGet(opticxdval);
				opticsxoffset = opticxdval;
				pvPut(opticsxoffset);

				sprintf(opticsyoffsetpv, "xrf1:optic%i:yoffset.VAL",(int)currentset);
				pvAssign(opticsyoffset,opticsyoffsetpv);
				pvGet(opticydval);
				opticsyoffset = opticydval;
				pvPut(opticsyoffset);

				sprintf(opticsszoffsetpv, "xrf1:optic%i:szoffset.VAL",(int)currentset);
				pvAssign(opticsszoffset,opticsszoffsetpv);
				pvGet(sourcezdval);
				opticsszoffset = sourcezdval;
				pvPut(opticsszoffset);

				sprintf(opticssxoffsetpv, "xrf1:optic%i:sxoffset.VAL",(int)currentset);
				pvAssign(opticssxoffset,opticssxoffsetpv);
				pvGet(sourcexdval);
				opticssxoffset = sourcexdval;
				pvPut(opticssxoffset);

				sprintf(opticssyoffsetpv, "xrf1:optic%i:syoffset.VAL",(int)currentset);
				pvAssign(opticssyoffset,opticssyoffsetpv);
				pvGet(sourceydval);
				opticssyoffset = sourceydval;
				pvPut(opticssyoffset);
			}
		}state monitoropticsInputs
		
	}




}


	

			

/* C Functions */
%{

static void printMessage( const char* pformat, ...)
{
	va_list pvar;
	FILE *fp = stdout;
	epicsTimeStamp now;
	char nowText[40];

	epicsTimeGetCurrent(&now);
	nowText[0] = 0;
	epicsTimeToStrftime(nowText, sizeof(nowText),
			"%Y/%m/%d %H:%M:%S.%03f", &now);
	fprintf(fp, "%s ", nowText);
	va_start(pvar, pformat);
	vfprintf(fp, pformat, pvar);
	va_end(pvar);
	fflush(fp);
}

}%	
