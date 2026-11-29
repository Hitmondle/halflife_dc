#ifndef HLDC_PROF_H
#define HLDC_PROF_H

#if HLDC_PROFILE
void Prof_LoadBegin( const char *map );
void Prof_LoadEnd( void );
void Prof_FrameMark( void );
void Prof_Draw( void );
BOOL Prof_ReadFile( HANDLE h, LPVOID buf, DWORD n, LPDWORD got, LPOVERLAPPED ov );
void Prof_ConsoleText( const char *msg );
#endif

#endif /* HLDC_PROF_H */
