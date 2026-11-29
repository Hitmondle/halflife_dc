#ifndef HLDC_PROF_H
#define HLDC_PROF_H

#if HLDC_PROFILE
void Prof_LoadBegin( const char *map );
void Prof_LoadEnd( void );
void Prof_FrameMark( void );
void Prof_Draw( void );
#endif

#endif /* HLDC_PROF_H */
