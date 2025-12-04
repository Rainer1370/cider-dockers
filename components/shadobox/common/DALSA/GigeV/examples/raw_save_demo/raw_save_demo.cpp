//============================================================================
//
// Demo showing saving of raw data container to disk as a ".gevbuf" file.
// (Image alone, Image plus Metadata, other(future) ).
// 
// It also stores the XML file used with the (".gevbuf") files for future use.
//

#include "stdio.h"
#include "cordef.h"
#include "GenApi/GenApi.h"	//!< GenApi lib definitions.
#include "gevapi.h"		//!< GEV lib definitions.
#include "dynaqueue.h" 
#include <sched.h>

#define MAX_NETIF					8
#define MAX_CAMERAS_PER_NETIF	32
#define MAX_CAMERAS		(MAX_NETIF * MAX_CAMERAS_PER_NETIF)

// Set an upper limit on the number of frames in a sequence 
// (so we don't fill the disk)
#define FRAME_SEQUENCE_MAX_COUNT 1024

// Set upper limit on chunk data size in case of problems with device implementation
// (Adjust this if needed).
#define MAX_CHUNK_BYTES	256

// Enable/disable transfer tuning (buffering, timeouts, thread affinity).
#define TUNE_STREAMING_THREADS 0

// Buffering/saving setup
//
// It buffers N frames up and writes it as a saveBuffer to disk.
// (256MB or so write size)
// It uses M saveBuffers to fill a disk file so a maximum size.
//

//#define MAX_FILE_SIZE	0x40000000     /* 1GB (testing) */
#define MAX_FILE_SIZE	0x100000000ll     /* 4GB */
//#define MAX_FILE_SIZE	0x1000000000ll     /* 64GB */

// Number of save threads in case disk is slow.
#define NUM_SAVE_THREADS 2

// Number of saveBuffers to use to write to disl
#define NUM_BUFFERS 16

// Number of acquisition buffers (to recv images)
#define NUM_ACQ_BUF	128


void *m_latestBuffer = NULL;
unsigned int m_frame_sequence_max_count = 0;
unsigned long m_write_time_low = 100000;
unsigned long m_write_time_high = 0;
int m_abort_sequence = 0;

#define FLUSH_BUFFERS_TO_FILE_FLAG  ((void *)(-1))

typedef struct tagMY_CONTEXT
{
	GEV_CAMERA_HANDLE	camHandle;
	int 				enable_sequence;
	uint64_t			frame_id;
	uint32_t			frame_count;
	uint32_t			frame_success_count;
	uint32_t			frame_timeout_count;
	uint32_t			frame_overflow_count;
	uint32_t			frame_bandwidth_count;
	uint32_t			frame_lost_count;
	uint32_t			frame_error;
	int				frame_error_value;
	uint32_t			missed_frame;
	uint32_t			current_frame_counter;
	uint64_t			last_block_id;
	BOOL				exit;
}MY_CONTEXT, *PMY_CONTEXT;

// Unique name (seconds resolution in filename)
static void _GetUniqueFilename_sec( char *filename, size_t size, char *basename)
{
	// Create a filename based on the current time (to 1 seconds)
	struct timeval tm;
	uint32_t years, days, hours, seconds;

	if ((filename != NULL) && (basename != NULL) )
	{
		if (size > (16 + sizeof(basename)) )
		{
	
			// Get the time and turn it into a 10 msec resolution counter to use as an index.
			gettimeofday( &tm, NULL);
			years = ((tm.tv_sec / 86400) / 365);
			tm.tv_sec = tm.tv_sec - (years*86400*365);
			days  = (tm.tv_sec / 86400);
			tm.tv_sec = tm.tv_sec - (days * 86400);
			hours = (tm.tv_sec / 3600);
			seconds = tm.tv_sec - (hours * 3600);						
															
			snprintf(filename, size, "%s_20%02d-%03d-%02d-%04d", basename, (years-30),days,hours, (int)seconds);
		}
	}
}

// Unique name (10 milliseconds resolution in filename)
static void _GetUniqueFilename_msec( char *filename, size_t size, char *basename)
{
	// Create a filename based on the current time (to 0.01 seconds)
	struct timeval tm;
	uint32_t years, days, hours, seconds;

	if ((filename != NULL) && (basename != NULL) )
	{
		if (size > (16 + sizeof(basename)) )
		{
	
			// Get the time and turn it into a 10 msec resolution counter to use as an index.
			gettimeofday( &tm, NULL);
			years = ((tm.tv_sec / 86400) / 365);
			tm.tv_sec = tm.tv_sec - (years*86400*365);
			days  = (tm.tv_sec / 86400);
			tm.tv_sec = tm.tv_sec - (days * 86400);
			hours = (tm.tv_sec / 3600);
			seconds = tm.tv_sec - (hours * 3600);						
															
			snprintf(filename, size, "%s_20%02d-%03d-%02d-%04d-%02d", basename, (years-30),days,hours, (int)seconds, (int)(tm.tv_usec/10000));
		}
	}
}

static unsigned long ms_timer_init( void )
{
   struct timeval tm;
   unsigned long msec;
   
   // Get the time and turn it into a millisecond counter.
   gettimeofday( &tm, NULL);
   
   msec = (tm.tv_sec * 1000) + (tm.tv_usec / 1000);
   return msec;
}


void PrintStatsHeader()
{
	printf("\n frame_id : total#  : #valid  :  #err  :  frmstatus  : #skip : wrt_lo : wrt_hi\n");
	return;
}
void PrintFrameStats( MY_CONTEXT *c, int errorFlag )
{
	const char *frame_err_str[] = { "    Ok     ", "  Pending  ", "  Timeout  ", "  Overflow ", "ResendLimit", " FrameLost ", "DeviceError"}; 
	if (c != NULL)
	{
		int index = (c->frame_error_value > 5) ? 5 : c->frame_error_value;
		uint32_t numerrors = c->frame_timeout_count + c->frame_overflow_count + c->frame_bandwidth_count + c->frame_lost_count + c->frame_error;

		printf("  %7ld : %7d : %7d : %6d : %11s : %5d : %ld : %ld ", c->frame_id, c->frame_count, c->frame_success_count, \
					numerrors, frame_err_str[index], c->missed_frame, m_write_time_low, m_write_time_high);
		
		if (errorFlag == 0)
		{
		//	printf("\n"); //?????
			printf("\r");
			fflush(stdout);
		}
		else
		{
			printf("\n");
		}	
	}
	return;
}

void CollectFrameStats( MY_CONTEXT *mycontext, GEV_BUFFER_OBJECT *img )
{
	int wraparound = 0;
	
	mycontext->frame_count += 1;
	mycontext->frame_error_value = img->status;
	if (img->status == 0)
	{
		// Track the frames received - make sure the id is incrementing properly
		mycontext->current_frame_counter++;
		if (img->id > mycontext->last_block_id)
		{
			wraparound = 0;
			if ( img->id != (mycontext->last_block_id + 1))
			{
				//missed_frame++;
				mycontext->missed_frame += img->id - (mycontext->last_block_id+1);
			}	
			mycontext->last_block_id = img->id;
		}	
		else
		{
			if ( (img->id < 65536) && (mycontext->last_block_id > 65530) )
			{ 
				// Std 16-bit block id - wrapped.	
				// Wrap around 
				if (wraparound == 0)
				{
					wraparound = 1;
					if (img->id  > 1)
					{ 
						// Missed frame(s) at wraparound....
						//mycontext->missed_frame += img->id - (65536 - mycontext->last_block_id);
					}	
				}	
				else
				{
					//missed_frame++;
					mycontext->missed_frame += img->id - mycontext->last_block_id;
				}
				mycontext->last_block_id = img->id;	
			}
			else
			{
				// Either extID or frame out-of-order 
				if (img->id < mycontext->last_block_id)
				{
					// Frame out of order (not supposed to happen)
					// (Fix up m issing frame count - not missing now)
					mycontext->missed_frame -= mycontext->last_block_id - img->id;
					mycontext->last_block_id = img->id;	
				}
				else
				{
					mycontext->missed_frame += img->id - mycontext->last_block_id;
					mycontext->last_block_id = img->id;	
				}
			}				
		}
		// Collect info
		mycontext->frame_success_count = mycontext->current_frame_counter;
		mycontext->frame_id = img->id;
				
		PrintFrameStats( mycontext, 0 );
	}	
	else
	{
		if ( img->status == 2 )
			mycontext->frame_timeout_count++;
		else if ( img->status == 3 )
			mycontext->frame_overflow_count++;
		else if ( img->status == 4 )
			mycontext->frame_bandwidth_count++;
		else if ( img->status == 5 )
			mycontext->frame_lost_count++;
		else
			mycontext->frame_error++;

		PrintFrameStats( mycontext, 1 );
	}	
}




char GetKey()
{
   char key = getchar();
   while ((key == '\r') || (key == '\n'))
   {
      key = getchar();
   }
   return key;
}

void PrintMenu()
{
   printf("GRAB CTL : [S]=stop, [1-9]=snap N, [G]=continuous, [A]=Abort\n");
   printf("SAVE CTL : [C]=Toggle Frame Sequence Capture To File (On/Off)\n");
   printf("MISC     : [Q]or[ESC]=end,      [F]=Select Pixel Format\n");
}

typedef struct _SAVE_CONTEXT 
{
	GEV_CAMERA_HANDLE camHandle;
	DQUEUE *queue;
	DQUEUE *empty;
	int save_inprogress;
	int id;
	int exit;
} SAVE_CONTEXT, *PSAVE_CONTEXT;


size_t m_image_size = 0;
int m_fileWrittenCount = 0;
size_t m_saveBufferSize = 0;
size_t m_maxBytesPerFile = 0;
char m_filesFolder[MAX_PATH] = {0};
size_t m_disk_blksize = 0;
int    m_buf_alignment = 0;
unsigned int m_minimumBandwidth = 20000;

int _GetFileSystemBlockSize( char *file_dir )
{
	struct stat statbuf;
	int fd;
	int blksize = 0;
	char tmpfile[MAX_PATH] = {0};
	strncat(tmpfile, file_dir, MAX_PATH);
	strncat(tmpfile, "tmpfile.tmp", MAX_PATH);
	fd = open( tmpfile, (O_WRONLY | O_CREAT | O_DIRECT | O_SYNC), 0666);
	if (fd > 0)
	{
		fstat(fd, &statbuf);
		blksize = statbuf.st_blksize;
		close(fd);
		unlink(tmpfile);
	}
	return blksize;
}

void _CalculateBufferSizes(void)
{
	size_t leftover, bunch;
	m_disk_blksize = _GetFileSystemBlockSize(m_filesFolder);
	m_buf_alignment = m_disk_blksize-1;

	// Buffers need to be a multiple of the disk blksize and aligned to the disk blksize for the 
	// DIRECT_IO to take advantage of DMA properly (some Linux kernels have relaxed the alignment
	// requirement - do it anyway)
	// 
	// leftover = (m_image_size % m_disk_blksize) 
	// bunch = (leftover * m_image_size)    - a base unit for optimized writing (multiple of image and block sizes)
	//
	leftover = (m_image_size % m_disk_blksize); 
	bunch = (leftover == 0) ? m_image_size : (leftover * m_image_size);   

	// Make 256MB blocksize to disk (closest image size boundary)- adjust filesize
	m_saveBufferSize = (bunch < 0x10000000ll) ? (bunch * ((0x10000000ll - bunch)/bunch)) : bunch;
	m_saveBufferSize = (m_saveBufferSize > 0x18000000ll) ? 0x18000000ll : m_saveBufferSize;
	m_maxBytesPerFile = m_saveBufferSize * ((MAX_FILE_SIZE - m_saveBufferSize)/m_saveBufferSize);
	if (m_saveBufferSize > MAX_FILE_SIZE)
	{
		m_maxBytesPerFile = m_saveBufferSize;
	}
}


extern "C"
{

static void * ImageStorageThread( void *context)
{
	SAVE_CONTEXT *svContext = (SAVE_CONTEXT *)context;
	if ( svContext != NULL)
	{
		int filedes = -1;
		int file_open = 0;
		size_t cnt = 0;
		size_t bytesWritten = 0;
		void *buffer = NULL;
		
		GevInitThreadRealtime();
		while(svContext->exit == 0)
		{
			unsigned long time0, time1, time_interval;
			//buffer = DQueuePend( svContext->queue, 5000);
			buffer = DQueuePend( svContext->queue, INFINITE);
			if ((buffer != NULL) && (buffer != FLUSH_BUFFERS_TO_FILE_FLAG))
			{
				char filename[MAX_PATH] = {0};
				svContext->save_inprogress = TRUE;

				// Process image to write.
				if (filedes == -1)
				{
					// Create a file.
					
					snprintf(filename, MAX_PATH, "%s/File_%04d", m_filesFolder, m_fileWrittenCount);	
					printf("\nfilename = %s  : numWr-%ld\n", filename, bytesWritten); //?????			
					m_fileWrittenCount++;
					
					filedes = open( filename, (O_WRONLY | O_CREAT | O_SYNC | O_DIRECT), 0666);   /* maybe O_SYN also */
					if ( filedes == -1 )
					{
						printf(" Error opening file %s - save thread exitting \n", filename);
						pthread_exit(&errno);
					}
					file_open = 1;
					cnt = 0;
					bytesWritten = 0;
				}
				
				// Write to file.
				time0 = ms_timer_init();
				cnt = write( filedes, buffer, m_saveBufferSize);
				time1 = ms_timer_init();
				time_interval = time1 - time0 + 1;
				if (cnt < 0)
				{
					m_abort_sequence = 1;
  					printf("\n ABORTING save sequence : Error %d writing file %s - save thread exitting \n", errno, filename);
    				
				}
				// Check if we need to close this file.
				bytesWritten += cnt;
				//printf("t%d > buffer = %p : byteswritten = %ld in %dms : err %d\n", svContext->id, buffer, bytesWritten, time_interval, errno);
				if (time_interval < m_write_time_low)
					m_write_time_low = time_interval;
				if (time_interval > m_write_time_high)
					m_write_time_high = time_interval;
				//printf(" buffer size = %ld  cnt = %ld  errno = %d \n", m_saveBufferSize,cnt,errno);

				if (bytesWritten >= m_maxBytesPerFile)
				{
					//printf("\n sv:t%d > Closing Full file : bytesWr = %lx \n", svContext->id, bytesWritten);
					close(filedes);
					file_open = 0;
					filedes = -1;
					svContext->save_inprogress = FALSE;
				}
				
				// Release empty buffer for reuse.
				DQueuePost( svContext->empty, buffer);
			}
			else
			{
				if (buffer == FLUSH_BUFFERS_TO_FILE_FLAG)
				{
					if (svContext->save_inprogress)
					{
						// Close the file
						if (file_open == 1)
						{
							//printf("sv:t%d > Closing Active file : bytesWritten = %lx\n",svContext->id, bytesWritten); 
							close(filedes);
							file_open = 0;
							filedes = -1;
						}	
						svContext->save_inprogress = FALSE;
					}
				}
			}
		}
		// Close the file (it it is open)
		if (file_open == 1)
		{
			close(filedes);
			filedes = -1;
		}
	}
	pthread_exit(0);
}

void * ImageCaptureThread( void *context)
{
	MY_CONTEXT *captureContext = (MY_CONTEXT *)context;

	GevInitThreadRealtime();
	if (captureContext != NULL)
	{
		int i = 0;
		char *curBuffer = NULL;
		int tindex = 0;
		size_t curFileSize = 0;
		size_t cnt = 0;
		int save_in_progress = 0;
		SAVE_CONTEXT *saveContext[NUM_SAVE_THREADS] = {0};
		pthread_t  saveTID[NUM_SAVE_THREADS];
		void *buffers[NUM_BUFFERS];
		void *buffstorage[NUM_BUFFERS];
		DQUEUE *availableBuffers = NULL;
		

		// Set up the aligned buffers and the queue of available buffers.
		availableBuffers = DQueueCreate( NUM_BUFFERS, Block);
		for (i = 0; i < NUM_BUFFERS; i++)
		{
			buffstorage[i] = malloc( m_saveBufferSize + m_disk_blksize);
			buffers[i] = (void *)(( (uintptr_t)buffstorage[i] + m_buf_alignment) & ~((uintptr_t)m_buf_alignment));
			DQueuePost( availableBuffers, buffers[i]);
		}
		
		// Set up save thread context and start the threads.
		for (i = 0; i < NUM_SAVE_THREADS; i++)
		{
			saveContext[i] = (SAVE_CONTEXT *)malloc(sizeof(SAVE_CONTEXT));
			saveContext[i]->exit = 0;
			saveContext[i]->id = i;
			saveContext[i]->queue = DQueueCreate( (NUM_BUFFERS+1), Block);
			saveContext[i]->empty = availableBuffers;
			pthread_create(&saveTID[i], NULL, ImageStorageThread, saveContext[i]); 
		}

		// Get the first buffer (in case we save)
		curBuffer = (char *)DQueuePend( availableBuffers, 0);
		
		// While we are still running.
		while(!captureContext->exit)
		{
			GEV_BUFFER_OBJECT *img = NULL;
			GEV_STATUS status = 0;
			
			// Wait for images to be received
			status = GevWaitForNextImage(captureContext->camHandle, &img, 1000);

			if ((img != NULL) && (status == GEVLIB_OK))
			{
				if (img->status == 0)
				{
					if (captureContext->enable_sequence && (curBuffer != NULL)) 
					{
						save_in_progress = 1;
						
						// Copy image data to buffer cache						
						if ( (cnt + m_image_size) >= m_saveBufferSize) 
						{
							// Buffer will fillwith this image
							int size_left;
							size_t end_size = m_image_size - (cnt + m_image_size) % m_saveBufferSize; 
							memcpy(&curBuffer[cnt], img->address, end_size);
							
							//printf("A - send buffer %p : end_size=%ld, cnt=%ld, curfile=%ld\n", curBuffer, end_size, cnt, curFileSize); //?????
							//DQueuePost( saveContext[tindex]->queue, buffers[curBuffer]);
							DQueuePost( saveContext[tindex]->queue, curBuffer);
							curFileSize += m_saveBufferSize;
							cnt = 0;
							
							// See if there is data left in image.
							size_left = m_image_size - end_size;
							if (size_left > 0)
							{
								char *imgptr = (char *)img->address;
								curBuffer = (char *)DQueuePend( availableBuffers, 0);
								if ( curBuffer != NULL )
								{
									memcpy(&curBuffer[0], &imgptr[end_size], size_left);
									cnt = size_left;
								}
								else
								{
									m_abort_sequence = 1;
 									printf("\n ABORTING save sequence : Not enough bandwidth to disk\n");
 									printf("Wait for slow write/save to finish ...\n");
								}
							}							
						}
						else
						{
							memcpy(&curBuffer[cnt], img->address, m_image_size);
							cnt += m_image_size;							
						}
						printf("id= %ld :  cnt = %lx : bufsz = %lx: fileSZ = %ld\r", img->id, cnt, m_saveBufferSize, curFileSize); fflush(stdout);
						//printf("id= %ld :  cnt = %lx : bufsz = %lx: fileSZ = %ld\r", img->id, cnt, m_saveBufferSize, curFileSize); fflush(stdout);
						if (curFileSize >= m_maxBytesPerFile)
						{
							//printf("\nsend Flush to close full file : cur = %lx, max = %lx\n", curFileSize, m_maxBytesPerFile); //?????
							DQueuePost( saveContext[tindex]->queue, FLUSH_BUFFERS_TO_FILE_FLAG);
							tindex++;
							if (tindex == NUM_SAVE_THREADS) tindex = 0;
							curFileSize = 0;
						}
					}
					if (m_abort_sequence) 
						captureContext->enable_sequence = 0;
					if ( !captureContext->enable_sequence )
					{
						// Close the file.
						if (save_in_progress == 1)
						{
							//printf("send Flush to close active file\n"); //?????
							DQueuePost( saveContext[tindex]->queue, FLUSH_BUFFERS_TO_FILE_FLAG);
							curFileSize = 0;
							cnt = 0;
							save_in_progress = 0;
						}
					}
				}
				GevReleaseImage( captureContext->camHandle, img);
				CollectFrameStats( captureContext, img);
			}
		}
		
		// Destroy the save thread
		for (i = 0; i < NUM_SAVE_THREADS; i++)
		{
			saveContext[i]->exit = 1;
			DQueuePost( saveContext[i]->queue, FLUSH_BUFFERS_TO_FILE_FLAG);
			pthread_join(saveTID[i], NULL);
			DQueueDestroy(saveContext[i]->queue);
			free(saveContext[i]);
		}
		DQueueDestroy(availableBuffers);
		for (i = 0; i < NUM_BUFFERS; i++)
		{
			if (buffstorage[i] != NULL) free(buffstorage[i]);
		}

	}
	pthread_exit(0);	
}

}


int GetNumber()
{
	char input[MAX_PATH] = {0};
	char *nptr = NULL;
	int num;

	num = scanf("%s", input);
	num = (int) strtol(input, &nptr, 10);

	if (nptr == input )
	{
		return -2;
	}
	return num;
}

#if 1
int GetPixelFormatSelection(GEV_CAMERA_HANDLE handle, int size, char *pixelFormatString)
{
	int status = -1;
	int count = 0;
	int type = 0;

	// Get the node map.
	GenApi::CNodeMapRef *Camera = static_cast<GenApi::CNodeMapRef*>(GevGetFeatureNodeMap(handle));
	if (Camera)
	{
		try 
		{
			// Access the PixelFormat (mandatory) enumeration
			GenApi::CEnumerationPtr ptrPixFormat = Camera->_GetNode("PixelFormat");
			GenApi::NodeList_t selection; 
			GenApi::StringList_t availableFormats; 
			ptrPixFormat->GetEntries( selection );
			
			// See if there is more than one possible format
			count = (int)selection.size();
			if (count == 1)
			{
				// Only one pixel format - this is it.
				status = GevGetFeatureValueAsString(handle, "PixelFormat", &type, size, pixelFormatString);
				return status;
			}
			else
			{
				// Multiple pixel formats available - Iterate to present them for selection.
				int numFormats = 0;
				int i = 0;
				int num = 0;
				int done = 0;
				for ( i = 0; i < count; i++ )
				{
					GenApi::CEnumEntryPtr entry( selection[i] );
					if ( (GenApi::NI != entry->GetAccessMode()) && ( GenApi::NA != entry->GetAccessMode()))
					{
						numFormats++;
						availableFormats.push_back(entry->GetSymbolic());
					}
				} 
							
				if ( numFormats > 1 )
				{
					while(!done)
					{
						printf("\n Multiple PixelFormats available - select one by index/id :\n");
						for ( i = 0; i < numFormats; i++ )
						{
							printf("    [%02d] = %s \n", i, (const char *)(availableFormats[i]));
						}
						printf("Enter index (0 to %d) :", (numFormats-1));
						fflush(stdout);
						num = GetNumber();
						if ((num >= 0) && (num < numFormats))
						{
							done = 1;
						}
						else
						{
							printf(" \t\t%d : <out of range> ",num);
						}
					}
				}
				else
				{
					num = 0;
					printf("\n Pixel format set to %s \n", (const char *)(pixelFormatString));					
				} 		
				strncpy(pixelFormatString, (const char *)(availableFormats[num]), size);
				status = 0;
			}
		}
		CATCH_GENAPI_ERROR(status);		
	}
	return status;
}
#endif

int main(int argc, char* argv[])
{
	GEV_DEVICE_INTERFACE  pCamera[MAX_CAMERAS] = {0};
	GEV_STATUS status;
	int numCamera = 0;
	int camIndex = 0;
	MY_CONTEXT context = {0};
	pthread_t  tid;
	char c;
	int done = FALSE;

	// Boost application RT response if needed.
	// GEV library already boosts data receive thread(s) internally)
	// SCHED_FIFO can cause many unintentional side effects.
	// SCHED_RR has fewer side effects.
	// SCHED_OTHER (normal default scheduler) is not too bad afer all.
	if (1)
	{
		//int policy = SCHED_FIFO;
		int policy = SCHED_RR;
		pthread_attr_t attrib;
		int inherit_sched = 0;
		struct sched_param param = {0};

		// Set an average RT priority (increase/decrease to tune performance).
		param.sched_priority = sched_get_priority_min(policy) + (sched_get_priority_max(policy) - sched_get_priority_min(policy)) / 2;
		
		// Set scheduler policy
		pthread_setschedparam( pthread_self(), policy, &param); // Don't care if it fails since we can't do anyting about it.
		
		// Make sure all subsequent threads use the same policy.
		pthread_attr_init(&attrib);
		pthread_attr_getinheritsched( &attrib, &inherit_sched);
		if (inherit_sched != PTHREAD_INHERIT_SCHED)
		{
			inherit_sched = PTHREAD_INHERIT_SCHED;
			pthread_attr_setinheritsched(&attrib, inherit_sched);
		}
	}

	//============================================================================
	// Greetings
	printf ("\nGigE Vision Library Example Program (raw_save_data) (%s)\n", __DATE__);

	//===================================================================================
	// Set default options for the library.
	{
		GEVLIB_CONFIG_OPTIONS options = {0};

		GevGetLibraryConfigOptions( &options);
		//options.logLevel = GEV_LOG_LEVEL_OFF;
		//options.logLevel = GEV_LOG_LEVEL_TRACE;
		options.logLevel = GEV_LOG_LEVEL_NORMAL;
		GevSetLibraryConfigOptions( &options);
	}

	//====================================================================================
	// DISCOVER Cameras
	//
	// Get all the IP addresses of attached network cards.

	status = GevGetCameraList( pCamera, MAX_CAMERAS, &numCamera);

	printf ("%d camera(s) on the network\n", numCamera);

	// Select the first camera found (unless the command line has a parameter = the camera index)
	if (numCamera != 0)
	{
		if (argc > 1)
		{
			sscanf(argv[1], "%d", &camIndex);
			if (camIndex >= (int)numCamera)
			{
				printf("Camera index out of range - only %d camera(s) are present\n", numCamera);
				camIndex = -1;
			}
		}

		if (camIndex != -1)
		{
			//====================================================================
			// Connect to Camera
			//
			// Direct instantiation of GenICam XML-based feature node map.
			int i;
			int type;
			UINT32 height = 0;
			UINT32 width = 0;
			UINT32 format = 0;
			UINT64 size;
			UINT64 payload_size = 0;
			int numBuffers = NUM_ACQ_BUF;
			PUINT8 bufAddress[NUM_ACQ_BUF];
			GEV_CAMERA_HANDLE handle = NULL;

			//====================================================================
			// Open the camera.
			status = GevOpenCamera( &pCamera[camIndex], GevExclusiveMode, &handle);
			if (status == 0)
			{
				GEV_CAMERA_OPTIONS camOptions = {0};
							
				// If there are multiple pixel formats supported on this camera, get one.
				if (0)
				{
					char feature_name[MAX_GEVSTRING_LENGTH] =  {0};
					//GetPixelFormatSelection( handle, sizeof(feature_name), feature_name);
					if ( GevSetFeatureValueAsString(handle, "PixelFormat", feature_name) == 0)
					{
						printf("\n\tUsing selected PixelFormat = %s\n\n", feature_name);
					}				
				}
		
				// Go on to adjust some API related settings (for tuning / diagnostics / etc....).
				// Adjust the camera interface options if desired (see the manual)
				GevGetCameraInterfaceOptions( handle, &camOptions);
				//camOptions.heartbeat_timeout_ms = 60000;		// For debugging (delay camera timeout while in debugger)
				camOptions.heartbeat_timeout_ms = 5000;		// Disconnect detection (5 seconds)
				camOptions.enable_passthru_mode = FALSE;
				camOptions.streamFrame_timeout_ms = 1001;		// Internal timeout for frame reception.
				camOptions.streamNumFramesBuffered = 4;		// Buffer frames internally.
				// Write the adjusted interface options back.
				GevSetCameraInterfaceOptions( handle, &camOptions);
			
				//===========================================================
				// Set up the frame information.....
				printf("Camera ROI set for \n");
				GevGetFeatureValue(handle, "Width", &type, sizeof(width), &width);
				printf("\tWidth = %d\n", width);
				GevGetFeatureValue(handle, "Height", &type, sizeof(height), &height);
				printf("\tHeight = %d\n", height);
				GevGetFeatureValue(handle, "PixelFormat", &type, sizeof(format), &format);
				printf("\tPixelFormat  = 0x%x\n", format);

				//
				// End frame info
				//============================================================
				
				if (status == 0)
				{
					//=================================================================
					// Set up a grab/transfer from this camera based on the settings...
					//
					// Calculate the size of the image buffers (No metadata in this demo)
					size = GetPixelSizeInBytes(GevGetUnpackedPixelType(format)) * width * height;
					m_image_size = size;
					
					_CalculateBufferSizes();

					printf("imgSize = %lx, saveBufSize = %lx, maxFileSize = %lx\n", m_image_size, m_saveBufferSize, m_maxBytesPerFile); 
					
					// Allocate image buffers - (image size or payload_size, whichever is larger)
					size = (payload_size > size) ? payload_size : size;
					for (i = 0; i < numBuffers; i++)
					{
						bufAddress[i] = (PUINT8)malloc(size);
						memset(bufAddress[i], 0, size);
					}
					
					m_frame_sequence_max_count =  MAX_FILE_SIZE / size;

					// Initialize a transfer with synchronous buffer handling.
					// (To avoid overwriting data buffer while saving to disk).
					status = GevInitializeTransfer( handle, SynchronousNextEmpty, size, numBuffers, bufAddress);

					// Create a thread to receive images from the API and save them
					context.camHandle = handle;
					context.exit = FALSE;
					pthread_create(&tid, NULL, ImageCaptureThread, &context); 
						
					 // Call the main command loop or the example.
					 PrintMenu();
					 while(!done)
					 {
						c = GetKey();
						// Stop
						if ((c == 'S') || (c=='s') || (c == '0'))
						{
								GevStopTransfer(handle);
						}
						//Abort
						if ((c == 'A') || (c=='a'))
						{
								GevAbortTransfer(handle);
						}
						// Snap N (1 to 9 frames)
						if ((c >= '1')&&(c<='9'))
						{
								for (i = 0; i < numBuffers; i++)
								{
									memset(bufAddress[i], 0, size);
								}

								PrintStatsHeader();
								if(c == '9')
								status = GevStartTransfer( handle, (UINT32)(1000));
								else
								status = GevStartTransfer( handle, (UINT32)(c-'0'));
								if (status != 0) printf("Error starting grab - 0x%x  or %d\n", status, status); 
						}
						// Continuous grab.
						if ((c == 'G') || (c=='g'))
						{
								for (i = 0; i < numBuffers; i++)
								{
									memset(bufAddress[i], 0, size);
								}
								{
									int ret = 0;
									// Enable capture by default.
									context.enable_sequence = 1;
									// Starting a save sequence - create a directory for the images
									_GetUniqueFilename_sec( m_filesFolder, MAX_PATH, (char *)"images");
									ret = mkdir( m_filesFolder, S_IRWXU | S_IRWXG | S_IROTH | S_IXOTH);
									if ( (ret == 0) || ((ret != 0) && (errno == EEXIST)) )
									{
										printf("START : Frame sequence saved in sub-directory %s\n", m_filesFolder);
										// Enable the save seqeunce to start.
										context.enable_sequence = 1;
									}
									else
									{
										printf("Error creating output directory for frame sequence\n");
									}
								}
								PrintStatsHeader();
								status = GevStartTransfer( handle, -1);
								if (status != 0) printf("Error starting grab - 0x%x  or %d\n", status, status); 
						}
						
						// Save Sequence (toggle)
						if ((c == 'C') || (c == 'c'))
						{
							if (context.enable_sequence == 0)
							{
								int ret = 0;
								// Starting a save sequence - create a directory for the images
								_GetUniqueFilename_sec( m_filesFolder, MAX_PATH, (char *)"images");
								ret = mkdir( m_filesFolder, 0777);
								if ( (ret == 0) || ((ret != 0) && (errno == EEXIST)) )
								{
									printf("START : Frame sequence saved in sub-directory %s\n", m_filesFolder);
									// Enable the save seqeunce to start.
									context.enable_sequence = 1;
								}
								else
								{
									printf("Error creating output directory for frame sequence\n");
								}
							}
							else
							{
								// End this sequence.
								context.enable_sequence = 0;
								printf("END : Frame sequence saved in sub-directory %s\n", m_filesFolder);
							}
						}

						if (c == '?')
						{
						   PrintMenu();
						}

						if ((c == 0x1b) || (c == 'q') || (c == 'Q'))
						{
							context.enable_sequence = 0; // End sequence if active.
							//GevStopTransfer(handle);
							GevAbortTransfer(handle);
							done = TRUE;
							context.exit = TRUE;
							pthread_join( tid, NULL);      
						}
					 }

					GevAbortTransfer(handle);
					status = GevFreeTransfer(handle);

					for (i = 0; i < numBuffers; i++)
					{	
						free(bufAddress[i]);
					}
				}
				GevCloseCamera(&handle);
			}
			else
			{
				printf("Error : 0x%0x : opening camera\n", status);
			}
		}
	}

	// Close down the API.
	GevApiUninitialize();

	return 0;
}

