<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN">
<!-- Copyright (c) 2011 Microsoft Corporation.  All rights reserved. -->
<!-- OwaPage = ASP.auth_logoff_aspx -->

<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.0 Transitional//EN"> 
<html>
<head>
<meta http-equiv="Content-Type" content="text/html; CHARSET=utf-8">
<title>Outlook - Sign out</title>
<link rel="shortcut icon" href="/owa/auth/15.2.2562/themes/resources/favicon.ico" type="image/x-icon">
<style>/*Copyright (c) 2003-2006 Microsoft Corporation.  All rights reserved.*/

body.rtl 
{
	text-align:right;
	direction:rtl;
}

body, .mouse, .twide, .tnarrow, form
{
    height: 100%;
    width: 100%;
    margin: 0px;
}

.mouse, .twide 
{
    min-width: 650px; /* min iPad1 dimension */
    min-height: 650px;
    position: absolute;
    top:0px;
    bottom:0px;
    left:0px;
    right:0px;
}

.sidebar 
{
    background-color:#0072C6;
}

.mouse .sidebar, .twide .sidebar
{
    position:absolute;
    top: 0px;
    bottom: 0px;
    left: 0px;
    display: inline-block;
    width: 332px;
}

.tnarrow .sidebar
{
    display: none;
}

.mouse .owaLogoContainer, .twide .owaLogoContainer
{
    margin:213px auto auto 109px;
    text-align:left     /* Logo aligns left for both ltr & rtl */
}

.tnarrow .owaLogo 
{
    display: none;
}

.mouse .owaLogoSmall, .twide .owaLogoSmall
{
    display: none;
}

.logonDiv 
{ 
	text-align:left;
}

.rtl .logonDiv 
{ 
	text-align:right;
}

.mouse .logonContainer, .twide .logonContainer
{
    padding-top: 174px;
    padding-left: 464px;
    padding-right:142px;
    position:absolute;
    top:0px;
    bottom: 0px;
    left: 0px;
    right: 0px;
    text-align: center;
}

.mouse .logonDiv, .twide .logonDiv
{
    position: relative;
    vertical-align:top;
    display: inline-block;
    width: 423px;
}

.tnarrow .logonDiv
{
    margin:25px auto auto -130px;
    position: absolute;
    left: 50%;
    width: 260px;
    padding-bottom: 20px;
}

.twide .signInImageHeader, .tnarrow .signInImageHeader
{
    display: none;
}

.mouse .signInImageHeader
{
    margin-bottom:22px;
}

.twide .mouseHeader
{
    display: none;
}

.mouse .twideHeader
{
    display: none;
}

input::-webkit-input-placeholder
{
    font-size:16px;
    color: #98A3A6;
}

input:-moz-placeholder 
{
    font-size:16px;
    color: #98A3A6;
}

.tnarrow .signInInputLabel, .twide .signInInputLabel
{
    display: none;
}

.mouse .signInInputLabel
{
    margin-bottom: 2px;
}

.mouse .showPasswordCheck
{
    display: none;
}

.signInInputText
{
    border:1px solid #98A3A6;
    color: #333333;
    border-radius: 0;
    -moz-border-radius: 0;
    -webkit-border-radius: 0;
    box-shadow: none;
    -moz-box-shadow: none;
    -webkit-box-shadow: none;
    -webkit-appearance:none;
    background-color: #FDFDFD;
	width:250px;
	margin-bottom:10px;
	box-sizing: content-box;
    -moz-box-sizing: content-box;
    -webkit-box-sizing: content-box;
}

.mouse .signInInputText 
{
    height: 22px;
    font-size: 12px;
    padding: 3px 5px;
    color: #333333;
	font-family:'wf_segoe-ui_normal', 'Segoe UI', 'Segoe WP', Tahoma, Arial, sans-serif;
	margin-bottom: 20px;
}

.twide .signInInputText, .tnarrow .signInInputText
{
    border-color: #666666;
    height: 22px;
    font-size: 16px;
    color: #000000;
    padding: 7px 7px;
	font-family:'wf_segoe-ui_semibold', 'Segoe UI Semibold', 'Segoe WP Semibold', 'Segoe UI', 'Segoe WP', Tahoma, Arial, sans-serif;
	margin-bottom:20px;
	width: 264px;
}

.divMain
{
	width: 444px;
}

.l
{
	text-align:left;
}
.rtl .l
{
	text-align:right;
}
.r
{
	text-align:right;
}
.rtl .r
{
	text-align:left;
}

table#tblMain
{
	margin-top: 48px;
	padding: 0px; 
}
table.mid
{
	width: 385px;
	border-collapse:collapse;
	padding: 0px; 
	color:#444444; 
}
table.tblConn
{
	direction:ltr;
}
td.tdConnImg
{
	width: 22px;
}
td.tdConn
{
	padding-top: 15px;
}
td#mdLft
{
	background: url("lgnleft.gif") repeat-y;
	width: 15px;
}
td#mdRt
{
	background: url("lgnright.gif") repeat-y;
	width: 15px;
}
td#mdMid
{
	padding: 0px 45px;
	background: #ffffff; 
	vertical-align: top;
}
td .txtpad
{
	padding: 3px 6px 3px 0px; 
}
.txt
{
	padding: 3px; 
	height: 2.2em;
}
input.btn
{
	color: #ffffff;
	background-color: #eb9c12;
	border: 0px; 
	padding: 2px 6px; 
	margin: 0px 6px; 
	text-align:center;
}
.btnOnFcs
{
	color: #ffffff;
	background-color: #eb9c12;
	border: 0px; 
	padding: 2px 6px; 
	margin: 0px 6px; 
	text-align:center;
}
.btnOnMseOvr
{
	color: #ffffff;
	background-color: #f9b133;
	border: 0px; 
	padding: 2px 6px; 
	margin: 0px 6px; 
	text-align:center;
}
.btnOnMseDwn
{
	color: #000000;
	background-color: #f9b133;
	border: 0px solid #f9b133;
	padding: 2px 6px; 
	margin: 0px 6px; 
	text-align:center;
}
.nowrap
{
	white-space:nowrap;
}
hr
{
	height: 0px; 
	visibility: hidden;
}

.wrng
{
	color:#ff6c00;
}
.disBsc
{
	color:#999999;
}
.expl
{
	color:#999999;
}
.w100, .txt
{
	width: 100%;
}
.txt
{
	margin: 0px 6px; 
}
.rdo
{
	margin: 0px 12px 0px 32px;
}
body.rtl .rdo
{
	margin: 0px 32px 0px 12px;
}
tr.expl td, tr.wrng td
{
	padding: 2px 0px 4px; 
}
tr#trSec td
{
	padding: 3px 0px 8px; 
}
/* language page specific styles */
td#tdLng
{
	padding: 12px 0px; 
}
td#tdTz
{
	padding: 8px 0px; 
}
select#selTz
{
	padding: 0px; 
	margin: 0px; 
}
td#tdOptMsg
{
	padding: 10px 0px; 
}
td#tdOptChk
{
	padding: 0px 0px 15px 65px;
}
td#tdOptAcc
{
	vertical-align:middle;
	padding: 0px 0px 0px 3px; 
}
select#selLng
{
	margin: 0px 16px;
}
/* logoff page specific styles */
td#tdMsg
{
	margin: 9px 0px 64px;
}
input#btnCls
{
	margin: 3px 6px; 
}
td.lgnTL, td.lgnBL
{
	width: 456px;
}
td.lgnTM
{
	background: url("lgntopm.gif") repeat-x;
	width: 100%;
}
td.lgnBM
{
	background: url("lgnbotm.gif") repeat-x;
	width: 100%;
}
td.lgnTR, td.lgnBR
{
	width: 45px;
}
table.tblLgn
{
	padding: 0px; 
	margin: 0px; 
	border-collapse:collapse;
	width: 100%;
}
.signInBg
{
	margin:0px;
}

.signInTextHeader
{
	font-size:60px;
	color:#404344;
	font-family:'wf_segoe-ui_normal', 'Segoe UI', 'Segoe WP', Tahoma, Arial, sans-serif;
	margin-bottom:18px;
	white-space: nowrap;
}

.signInInputLabel
{
	font-size:12px;
	color:#666666;
	font-family:'wf_segoe-ui_normal', 'Segoe UI', 'Segoe WP', Tahoma, Arial, sans-serif;
}

.signInCheckBoxText
{
	font-size:12px;
	color:#6A7479;
	font-family:'wf_segoe-ui_semilight', 'Segoe UI Semilight', 'Segoe WP Semilight', 'Segoe UI', 'Segoe WP', Tahoma, Arial, sans-serif;
	margin-top:16px;
}

.twide .signInCheckBoxText, .tnarrow .signInCheckBoxText
{
    font-size: 15px;
}

.signInCheckBoxLink
{
	font-size:12px;
	color:#0072C6;
	font-family:'wf_segoe-ui_semilight', 'Segoe UI Semilight', 'Segoe WP Semilight', 'Segoe UI', 'Segoe WP', Tahoma, Arial, sans-serif;
}

.signInEnter
{
	font-size:22px;
	color:#0072C6;
	font-family:'wf_segoe-ui_normal', 'Segoe UI', 'Segoe WP', Tahoma, Arial, sans-serif;
	margin-top:20px;
}

.twide .signInEnter
{
	margin-top:17px;
	font-size: 29px;
}

.tnarrow .signInEnter 
{
	margin-top:2px;
	font-size: 29px;
	position: relative;
	float: left;
	left: 50%;
}

.signinbutton 
{
    cursor:pointer;
    display:inline
}

.mouse .signinbutton
{
    padding: 0px 8px 5px 8px;
    margin-left: -8px;
}

.rtl .mouse .signinbutton
{
    margin-right: -8px;
}

.tnarrow .signinbutton 
{
	position: relative;
	float: left;
	left: -50%;
}

.shellDialogueHead
{
	font-size:29px;
	color:#0072C6;
	font-family:'wf_segoe-ui_semilight', 'Segoe UI Semilight', 'Segoe WP Semilight', 'Segoe UI', 'Segoe WP', Tahoma, Arial, sans-serif;
}

.mouse .shellDialogueHead 
{
    line-height: 35px;
    margin-bottom: 10px;
}

.twide  .shellDialogueHead, .tnarrow .shellDialogueHead
{
	line-height:34px;
	margin-bottom: 12px;
}

.shellDialogueMsg
{
	font-size:13px;
	color:#333333;
	font-family:'wf_segoe-ui_normal', 'Segoe UI', 'Segoe WP', Tahoma, Arial, sans-serif;
	line-height:18px;
}

.twide .shellDialogueMsg, .tnarrow .shellDialogueMsg
{
    font-size: 15px;
}

.headerMsgDiv 
{
    width: 350px;
    margin-bottom: 22px;
}

.twide .headermsgdiv
{
    margin-bottom: 30px;
}

.tnarrow .headermsgdiv
{
    width: 260px;
    margin-bottom: 30px;
}

.signInError
{
	font-size:12px;
	color:#C1272D;
	font-family:'wf_segoe-ui_semilight', 'Segoe UI Semilight', 'Segoe WP Semilight', 'Segoe UI', 'Segoe WP', Tahoma, Arial, sans-serif;
	margin-top:12px;
}

.passwordError
{
    color: #A80F22;
	font-family:'wf_segoe-ui_normal', 'Segoe UI', 'Segoe WP', Tahoma, Arial, sans-serif;
    line-height: 18px;
}

.mouse .passwordError
{    
    margin-top: 10px;
    font-size: 13px;
}

.twide .passwordError, .tnarrow .passwordError
{
    margin-top: 12px;
    font-size: 15px;
}

.signInExpl
{
	font-size:12px;
	color:#999999;
	font-family:'wf_segoe-ui_semilight', 'Segoe UI Semilight', 'Segoe WP Semilight', 'Segoe UI', 'Segoe WP', Tahoma, Arial, sans-serif;
	margin-top:5px;
}

.signInWarning
{
	font-size:12px;
	color:#C1272D;
	font-family:'wf_segoe-ui_semilight', 'Segoe UI Semilight', 'Segoe WP Semilight', 'Segoe UI', 'Segoe WP', Tahoma, Arial, sans-serif;
	margin-top:5px;
}

input.chk
{
	margin-right:9px;
	margin-left:0px;
}

.imgLnk
{
	vertical-align: middle;	
	line-height:2;
	margin-top: -2px;
}

.signinTxt
{
	padding-left:11px;
	padding-right:11px;     /* Needed for RTL, doesnt hurt to add this for LTR as well */
}

.hidden-submit { 
    border: 0 none; 
    height: 0; 
    width: 0; 
    padding: 0; 
    margin: 0; 
    overflow: hidden; 
} 

.officeFooter
{
    position:absolute;
    bottom: 33px;
    right: 45px;
}

.tnarrow .officeFooter
{
    display: none;
}
</style>
<style>body, textarea
{
	font-family:Segoe UI,Helvetica,Arial,sans-serif;
	font-size:9.75pt;
}
.bld, .ur
{
	font-weight:bold;
}
.nbMnuItm
{
	font-size:9.75pt;
}

/* Folder Unread font weight */
.fufw
{
	font-weight: bold;
}

/* Folder font weight when there are no unread items*/
.fnufw
{
	font-weight: normal;
}

.bld, div.vlv .ur
{
	font-weight:bold;
}
#divBrandBtns
{
	font-size: 100%;
}

#divConvTopic
{
	font-size:18pt;
}

/* Sender text in the Date View Reading Pane*/
#divSender > span,
/* Sender text in the Date View Meeting pages*/
#divSn > span,
/* Sender name in the conversation Reading Pane */
.divExp > #divExpHdr > .divSn > span
{
	font-size: 15pt;
}

.fbBiu 
{
	font-family:Courier New;
	font-size:17px;
}

/* Table containing grid of color cells */
table#tblPckr 
{
	font-size:0px;
}

/* Misc elements that can appear inside of a recipient well */
.rwW a, .rwW strong, .rwW em, .rwW u 
{
	font-weight:normal;
	font-style:normal;
}

.dyTms 
{
	font-size:xx-small;
}

/* Week number cell */
.dpWN 
{
	font-size:7.5pt;
}

/* Freebusy free */
.fb0 
{
	font-weight:normal;
}

/* Time strip outer container */
.timeStripLine
{
	font-family: Segoe UI Light,Helvetica,Arial,sans-serif;
}
/* Calendar Time Strip Left text */
.timeStripLeft
{
	font-size:15pt;
}

/* Calendar Time Strip Right text */
.timeStripRight
{
	font-size:8.25pt;
}
/* monthly view day name */
#divMonthlyViewDateName
{
	font-family: Segoe UI Light,Helvetica,Arial,sans-serif;
	font-size: 16.5pt
}
/* Day number in calendar view header */
#spanDayName
{
	font-size:14pt;
}

.calHD
{
	font-family: Segoe UI Light,Helvetica,Arial,sans-serif;
}

.calHDTdy
{
	font-family: Segoe UI,Helvetica,Arial,sans-serif;
}

/* View header (2)*/
.calHD > #spanDayName,
.calHDTdy > #spanDayName
{
	font-size: 21pt;
}

/* View header (2)*/
.calHD > #spanWeekDayName
{
	font-size: 13pt;
}

/* View header (2, today) */
.calHDTdy > #spanWeekDayName
{
	font-size: 13pt;
}

/* Weekday Header in Calendar month view, Current month name*/
.weekdayHeader, #divCurrMonth, .currentMonth
{
	font-size:13.5pt;
	font-family: Segoe UI Light,Helvetica,Arial,sans-serif;
}

/* Previous/Next month name */
#divPrevMonth, #divNextMonth
{
	font-size:8.25pt;
	font-family: Segoe UI Light,Helvetica,Arial,sans-serif;
}

/* Monthly view weekly selector */
#divWeekNumber
{
	font-size: 15pt;
	font-family: Segoe UI Light,Helvetica,Arial,sans-serif;
}

.weekdayName
{
	font-size: 13pt;
	font-family: Segoe UI Light,Helvetica,Arial,sans-serif;
}

#divYearMonthBar
{
	font-size: 9.75pt;
	font-family: Segoe UI Light,Helvetica,Arial,sans-serif;
}	

/* Calendar events content (line 2 and line 3)*/
.visLn
{
	font-size:8.25pt;
}
/* Subject text in visual */
.visSbj
{
	font-weight:bold;
	font-size: 9.75pt;
}

/* gh - group header */
/* Note: tr.gh background color is defined above the selection styles, so 
that it doesn't override them */
.tdHdr 
{
	font-family:Arial;
	font-size:160%;
}

/* read contact titlebar displayname */
span.nm 
{
	font-size:130%;
	font-weight:bold;
}

.abArrw 
{
	font-family:Courier New;
}

.mid tr
{
	font-size:10pt;
}

.tdCopy 
{
	font-size:80%;
}

input#txtcp 
{
	font-size:100%;
}

/* Attachment well in read */
/* Root recipient well div */
/* Font height div */
/* Time strip right cell containing decoration */
/* div container of image and input */
/* textbox for create new / rename folder */
/* Folder list 'create new folder' input box */
/* Logon.css styles */
select, input, textarea, button, label, pre, 
.awRW, .edtSubj,
textarea#taAn, table#tblErr, td#tdErrHdCt, div#divFH, 
div#divNFld, div#divRFld, input#txtNFld,
body.owaLgnBdy 
{
	font-size:100%;
}


/* DL recipient */
/* Date picker month cell - busy day */
/* Free/busy tentative/busy/oof */
/* Subject text in visual */
/* gh - group header */
/* Note: tr.gh background color is defined above the selection styles, so 
that it doesn't override them */
/* Voice Message Audio Notes td*/
/* read contact section column */
/* read contact line under address section header columns */
/* notification header bold subject text */
/* AD organization tree person heading */
/* Title of a section in the form*/
/* Cell with title of a field in details section */
/* Cell with title of a field in details section (rtl) */
/* Section separator cell (with title) */
/* Date picker month cell - busy day */
.bld, .ur, .nwItmTxtFrm, span.bld,
.rwDL, .moSctTxt, .lyt .hdr, .lyt .sugHdr, 
.dyTms .dy, table#tblDpM td.b, .fb1, .visSbj, tr.gh td, 
.bold, span#spnPn, table#tblCnts .sct, 
table#tblCnts .bLn, div#divNtfyItmSb, .adMgHd, .cntTabCT,
.cntDetPT, body.rtl .cntDetPT, .cntSepT, #spnMbQtUsg, 
.pvwLabel
{
	font-weight:bold;
}

/* Subject text in Date View Reading Pane */
.readFormSubjectContainer
{
	font-size:18pt;
}

/* Font color for new value of modified props from meeting update highlight  */
.fbItalics, span#spnCmpI 
{
	font-style:italic;
}

/* Open as web page link in attachment well */
.wvsn, .rtl .wvsn 
{
	font:normal 85% Tahoma, Sans Serif, Arial;
}

.errDesc #errMsg, .errHd 
{
	font-size:130%;
}

/* Date picker div -- in drop down mode */
.dp, .dpDD 
{
	font-size:8pt;
}

/* Address Book and contact multi-line list view styles */
/* Information column */
/* Notes text area */
.mlIL span#abc, .txtBdy, .cntNot 
{
	font-size:100%;
}

.mbqtTxt, input.btn, .btnOnFcs, .btnOnMseOvr, .btnOnMseDwn 
{
	font-size:95%;
}

/* Webready.css */
.tbWIB, .tbEIB 
{
	font:normal 95% Tahoma, Sans Serif, Arial;
}

/* User name in the header*/
.userTileTxt
{
	font-size: 11pt;
}

/* Sign out string in the header*/
#aLogOff > .userTileTxt
{
	font-family: Segoe UI Light,Helvetica,Arial,sans-serif;
}

#divBrandOrgName
{
	font-size: 14pt;
}

#divBrandOrgLive
{
	font-size: 7pt;
}

/* Live Header Links displayed in Datacenter OWA*/
.brandBarLink
{
	font-size: 10pt;
}

/* Context Menu Span Header*/
span#spnHdr
{
	font-size: 14pt;
}

/* Subject field in the Reading Pane*/
#divList #txtSubj
{
	font-size: 16pt;
}

/* Navigation Tree font size*/
div#divTr,
/* Buddy list tree font size*/
div#divTrBddy
{
	font-size: 9pt;
}

/* Group header in the VLV */
.gbIL > .gh
{
	font-family: Segoe UI Light,Helvetica,Arial,sans-serif;
	font-size: 12pt;
}

/* Different folder name in an expanded conversarion in the list view */
.cvIL > .df
{
	font-size: 9pt;
}

/* First Line in the messaging VLV */
.baseIL > #vr
{
	font-size: 9.75pt;
}

/* Second Line in the messaging VLV */
.baseIL > #sr
{
	font-size: 9pt;
}

/* Sent date/time label in the conversations reading pane and read message form */
#spnSent,
/* Folder names in conversation reading pane */
.itmPrt #divFs,
/* Sent field in meeting requests */
.snt
{
	font-size: 7.5pt;
}

/* Recipient well labels (E.g.: To, From, Cc) */
.roWellLabel,
/* Content text of the recipient wells */
.roWellWrap,
/* Recipient well content text in message header */
.roHdrRow,
/* Recipient well for Categories*/
.roCatAttWellLabel,
/* Categories in the recipient well*/
.spanCatContainer
{
	font-size: 8.25pt;
}

/* VLV Headers ("Arrage By", "Newest on Top", etc )*/
#divVLV #divHeaders
{
	font-size: 7.5pt;
}

/* Number text in the Header alert buttons*/
.alertBtnMixed .alertBtnTxt
{
	font-size: 24pt;
	font-weight: bold;
}

/* Text in the search box.*/
/* NOTE: If it is higher than 10pt it will not look good in Firefox with the current layout. */
div#divSearch
{
	font-size: 9.75pt;
}

/* Sender name in the collapsed item conversation */
.divClps .divSn,
/* Drafts text in a collapsed draft */
.divClps #divSn span
{
	font-size: 12pt;
}

/* Message content preview in collapsed item conversation */
.divClps #divSm,
/* Date in the collapsed item conversation */
.divClps > #divDt
{
	font-size: 9pt;
}

/* Group Headers in the tree*/
#divTr a.trNdGpHd,
#divTrBddy a.trNdGpHd
{
	font-size: 9.75pt;
}

/* Infobars text */
#divIB
{
	font-size: 9pt;
}

/*Context menu Large Menu Item text */
.mnuItmTxtHdr
{
	font-size: 13.5pt;
}

/*Context menu Small Menu Item text */
.mnuItmTxtItm,
.mnuItmTxtItmIndented
{
	font-size: 9pt;
}

/* datepicker head */
.dpDOW, .monthPickerYear
{
	font-family: Segoe UI Light,Helvetica,Arial,sans-serif;
}

#spanDate
{
	font-size: 13.5pt;
	font-family: Segoe UI,Helvetica,Arial,sans-serif;
}	

.todayCell > #divMonthlyViewDateName
{
	font-family: Segoe UI,Helvetica,Arial,sans-serif;
}

/* Accepted/Declined/Tentative/Canceled text in a meeting response/cancellation */
#divMtgHeaderTxt,
/* Remove From Calendar link in meeting cancellations*/
#divMtgCancelLink
{
	font-size: 15pt;
}

#divMtgCancelLink
{
	font-family: Segoe UI Light,Helvetica,Arial,sans-serif;
	font-weight: lighter;	
}

/* Editable subject in edit mode */
/* Although this style seems redundant, if we don't set it explicitly here, */
/* the edit box will have a different font.*/ 
INPUT#txtSubj
{
	font-family:Segoe UI,Helvetica,Arial,sans-serif;
}

/* Fix E14:261851 Mac FF browse buttons get clipped because they grow with the font size */
input.fileField
{
	font-size: 8.5pt;
}

/*-------------------------------------------
  Notification Dialogs
-------------------------------------------*/
.notificationsDialogTitle
{
	font-size: 13.5pt;
}
.notificationsDialogDescription
{
	font-size: 9pt;
}
.divNotificationsColumn2,
.divNotificationsColumn3
{
	font-size: 9pt;
}
.divNotificationsColumn1Row1
{
	font-size: 9.75pt;
}
.divRemindersDueInTime
{
	font-size: 27pt;
}
.reminderNow
{
	font-size: 9.75pt;
}

/*-------------------------------------------
  Chat Window Styles
-------------------------------------------*/
#rdArea pre, #compose > #txtArea > #txtBox
{
	font-family: Segoe UI,Helvetica,Arial,sans-serif;
	font-size: 9pt;
}
.actBarTxt
{
	font-size:8.25pt;
}
#prTtl
{
	font-size: 8.25pt; /* TODO: remove */
}


/*-------------------------------------------
  View Menu Styles
-------------------------------------------*/
.vwMnTtl
{
	font-size: 13.5pt;
}
.vwMnCap
{
	font-size: 8.25pt;
}
</style>
<script>
//  flogon.js
//
//  This file contains the script used by Logon.aspx
//
//Copyright (c) 2003-2006 Microsoft Corporation.  All rights reserved.

/// <summary>
/// OnLoad handler for logon page
/// </summary>
window.onload = function ()
{
    // If we are replacing the current window with the logon page, initialize the logon page UI now
    //
    if (a_fRC)
        initLogon();

    // Otherwise we need to find the window to replace with the logon page and redirect that window
    //
    else
        redir();
};

/// <summary>
/// Initializes the logon page
/// </summary>
function initLogon()
{
    try
    {
        //
        // we don't call document.execCommand("ClearAuthenticationCache","false"); anymore. As a part of the Pending-Notification
        // infrastructure, we are making a change to make sure startpage does not get loaded more than once. This solution is cookie
        // based. This execCommand was clearing all cookies in the scenario when a user logged on from a child window during an
        // FBA timeout. We do not want that to happen anymore. If this breaks anything, we may need to consider a different solution.
        //
        // Old Comments:
        // If the "Clear the Authentication Cache" flag is set to true and
        // we are coming from the logoff page , clear the cache. See bug 41770 and 5840 for details.
        //

        // Logoff the S-Mime control.
        //
        LogoffMime();
    }
    catch (e) { }

    // Check for username cookie
    //
    var re = /(^|; )logondata=acc=([0|1])&lgn=([^;]+)(;|$)/;
    var rg = re.exec(document.cookie);

    if (rg)
    {
        // Fill in username, set security to private, and restore the "use basic" selection
        //

        gbid("username").value = rg[3];

        try
        {
            var signInErrorElement = gbid("signInErrorDiv");
            if (signInErrorElement)
            {
                signInErrorElement.focus();
            }
            else
            {
                gbid("password").focus();
            }
        }
        catch (e)
        {}

        if (gbid("chkPrvt") && !gbid("chkPrvt").checked)
        {
            gbid("chkPrvt").click();
        }

        if (rg[2] == "1" && gbid("chkBsc"))	// chkBsc doesn't exist if the request comes from ECP
            gbid("chkBsc").click();

    }
    else
    {
        // The variable g_fFcs is set to false when the password gains focus,
        // so that we don't accidentally set focus to the username field while
        // the user is typing their password
        //
        if (g_fFcs)
        {
            try
            {
                gbid("username").focus();
            }
            catch (e)
            { }
        }
    }

    // OWA Premium currently supports
    // IE 7+, Safari 3+, Firefox 3+ for Windows / Mac
    if (IsOwaPremiumBrowser() && gbid("chkBsc"))	// chkBsc doesn't exist if the request comes from ECP
        gbid("chkBsc").disabled = false;

    // Are cookies enabled?
    //
    var sCN = "cookieTest";

    document.cookie = sCN + "=1";
    var cookiesEnabled = document.cookie.indexOf(sCN + "=") != -1;

    if (cookiesEnabled == false)
    {
        shw(gbid("cookieMsg"));
        hd(gbid("lgnDiv"));
    }

    // Show the public/private warning message
    clkSec();
}


/// <summary>
/// Finds the frame we want to load the logon page into, and then loads it there
/// </summary>
function redir()
{
    var o = window;

    // If we're in a dialog, open a logon window and close the dialog - this
    // basically inlines a version of opnWin() so that we don't need to include
    // uglobal.js in logon.aspx
    //
    try
    {
        if (o.dialogArguments)
        {
            var sWN = new String(Math.round(Math.random() * 100000));
            var sF = "toolbar=0,location=0,directories=0,status=1,menubar=0,scrollbars=1,resizable=1,width=800,height=600";
            var iT = Math.round((screen.availHeight - 600) / 2);
            var iL = Math.round((screen.availWidth - 800) / 2);
            sF += ",top=" + iT + ",left=" + iL;

            // Fix for E12 14838.  Need to open this window from the window that opened us, because opening it from this dialog
            // which we are about to close can cause the auth cookies to not propagate to the window that opened this dialog.
            //
            var op = o.dialogArguments.opener;
            try
            {
                if (op)
                    op.open(a_sCW, sWN, sF);
            }
            catch (e)
            { }

            o.close();
            return;
        }
    }
    catch (e)
    { }

    // The url to redirect to after logon
    //
    var sUrl = a_sUrl;

    // Find the outermost OWA frame
    //
    while (1)
    {
        try
        {
            // Try to move up one window/frame
            //
            if (!(o.frameElement && o.frameElement.ownerDocument))
                break;

            var oF = o.frameElement.ownerDocument.parentWindow || // IE name
                    o.frameElement.ownerDocument.defaultView;     // W3C name

            // If we're not in an OWA/ECP window, we've found the frame to replace
            //
            if (!oF || (!oF.g_fOwa && !oF.g_fEcp))
                break;

            // Move up a frame
            //
            o = oF;

            // We're replacing something other than the current frame,  we'll just
            // log back in to the default start page if the frame doesn't provide a url
            //  for relogon. The frame should provide a global method GetReloadUrl
            // if it wants to keep current state.
            // $NOTES: ECP needs to keep the current frame state after re-logon.
            sUrl = o.GetReloadUrl ? "&url=" + encodeURIComponent(o.GetReloadUrl()) : "";
        }
        // Either we're at the top, or access was denied - either way, stop
        //
        catch (e)
        {
            break;
        }
    }

    // See if the window was opened by another window
    //
    try
    {
        var oW = o.opener;

        // If it was opened by another OWA/ECP window, take it over
        //
        if (oW && (oW.g_fOwa || oW.g_fEcp))
        {
            // Center and resize the window
            //
            var iX = Math.round((screen.availWidth - 800) / 2);
            var iY = Math.round((screen.availHeight - 600) / 2);
            o.moveTo(iX, iY);
            o.resizeTo(800, 600);

            // Close the window after logging in
            //
            sUrl = "&url=" + encodeURIComponent(a_sCW);
        }
    }
    // We don't have access to the opener window, so it couldn't be part of OWA
    //
    catch (e) { }

    // Redirect the window
    //
    if (o.navigate)
        o.navigate(a_sLgn + sUrl);
    else
        o.location = a_sLgn + sUrl;
}

/// <summary>
/// Show an element
/// </summary>
/// <param name="o">Element to show</param>
function shw(o)
{
    o.style.display = "";
}

/// <summary>
/// Hide an element
/// </summary>
/// <param name="o">Element to hide</param>
function hd(o)
{
    o.style.display = "none";
}

/// <summary>
/// OnClick handler for the show private explanation 
/// </summary>
function clkSecExp(id)
{
    var o = gbid(id);

    if (o.tagName == "IMG")
        o = o.parentNode;

    switch (o)
    {
        case gbid("lnkShwSec"):
            hd(gbid("lnkShwSec"));
            shw(gbid("lnkHdSec"));
            shw(gbid("prvtExp"));
            gbid("lnkHdSec").focus();
            break;
        case gbid("lnkHdSec"):
            shw(gbid("lnkShwSec"));
            hd(gbid("lnkHdSec"));
            hd(gbid("prvtExp"));
            gbid("lnkShwSec").focus();
            break;
    }
}

/// <summary>
/// onkeydown handler for the show private explanation 
/// </summary>
function kdSecExp(id)
{
    // When user press space bar, we shall treat it as click.
    if (window.event.keyCode == 32)
    {
        clkSecExp(id);
    }
}

/// <summary>
/// OnClick handler for the security radio buttons
/// </summary>
function clkSec()
{
    if (gbid("chkPrvt") == null) {

        // If the private checkbox is not present in the page there is nothing we should do here
        //
        return;
    }

    // Display/hide the warning message
    //
    var c = gbid("chkPrvt").checked;

    gbid("prvtWrn").style.display = c ? "" : "none";

    // Update flags and username cookie
    //
    if (c)
    {
        document.logonForm["flags"].value |= 4;
    }
    else
    {
        document.logonForm["flags"].value &= ~4;

        // Remove the cookie by expiring it
        //
        var oD = new Date();
        oD.setTime(oD.getTime() - 9999);
        document.cookie = "logondata=; expires=" + oD.toUTCString();
        document.cookie = "PrivateComputer=; path=/; expires=" + oD.toUTCString();
    }
}

/// <summary>
/// OnClick handler for the use owa basic checkbox
/// </summary>
function clkBsc()
{
    // Display/hide the warning message
    //
    var c = gbid("chkBsc").checked;
    gbid("bscExp").style.display = c ? "" : "none";

    if (c)
        document.logonForm.flags.value |= 1;
    else
        document.logonForm.flags.value &= ~1;
}

function checkSubmit(e) {
    if (e && e.keyCode == 13) {
        // Since we are explicitly handling the click prevent the default implicit submit  
        if (e.preventDefault) {
            e.preventDefault();
        }

        clkLgn();
    }
} 


/// <summary>
/// OnClick handler for the logon button
/// </summary>
function clkLgn()
{
    // Add performance marker for Logon page as the item name defined in the spec:
    // http://exweb/14/Specs/E14 Spec Library/Client side perf marker definition.xlsx
    //
    addPerfMarker("Logon.Start");

    var p = false;

    if (gbid("chkPrvt")) {
        p = p | gbid("chkPrvt").checked;
    }
    else
    {
        p = true;
    }

    // If security is set to private, add a cookie to persist username and basic setting
    // Cookie format: logondata=acc=<1 or 0>&lgn=<username>
    //
    if (p)
    {
        // Calculate the expires time for two weeks
        //
        var oD = new Date();
        oD.setTime(oD.getTime() + 2 * 7 * 24 * 60 * 60 * 1000);
        var sA = "acc=" + (gbid("chkBsc") && gbid("chkBsc").checked ? 1 : 0);
        var sL = "lgn=" + gbid("username").value;
        document.cookie = "logondata=" + sA + "&" + sL + "; expires=" + oD.toUTCString();
        document.cookie = "PrivateComputer=true; path=/; expires=" + oD.toUTCString();
    }

    if (gbid("showPasswordCheck").checked)
    {
        passwordElement = gbid("password");
        passwordTextElement = gbid("passwordText");
        passwordElement.value = passwordTextElement.value;
    }

    // We clean the post back cookie in order to indicate that the credentials post is legitimate (and not history postback)
    //
    document.cookie = "PBack=0; path=/";
    document.logonForm.submit();
}

/// <summary>
/// OnClick handler for the retry button
/// </summary>
function clkRtry()
{
    window.location.reload();
}

/// <summary>
/// OnClick handler for the ok button after changing password (will go to owa/)
/// </summary>
function clkReLgn()
{
    window.location.href = '../';
}

/// <summary>
/// GetElementByID from Document
/// </summary>
/// <param name="s">Id of the Element</param>
function gbid(s)
{
    return document.getElementById(s);
}

/// <summary>
/// Is the Client IE 7, Safari 3, Firefox 3 or Above
/// Note The rules should match owa\bin\core\Utlities.cs@IsDownLevelClient
/// </summary>
function IsOwaPremiumBrowser()
{
    var ua = navigator.userAgent;
    var av = navigator.appVersion;
    var mac = (av.indexOf('Mac') != -1);
    var win = ((av.indexOf('Win') != -1) || (av.indexOf('NT') != -1));

    // If you change the follow browser check logic, change utility.js as well.
    // We have duplicate logic because otherwise logon page must include more code than necessary.
    //
    var ie = (ua.indexOf("MSIE ") != -1);
    var firefox = (ua.indexOf("Firefox/") != -1 && ua.indexOf("Gecko/") != -1 && Array.every);
    var safari = (ua.indexOf("Safari") != -1 && ua.indexOf("WebKit") != -1);
    var version = 2.0;

    if (ie)
    {
        version = parseFloat(ua.replace(/^.*MSIE /, ''));
    }
    else if (firefox)
    {
        version = parseFloat(ua.replace(/^.*Firefox\//, ''));
    }
    else if (safari)
    {
        version = parseFloat(ua.replace(/^.*Version\//, ''));
    }
    else
    {
        version = parseInt(av);
    }

    if (win)
    {
        if (ie)
            return (version >= 7.0);
        else if (safari)
            return (version >= 3.0);
        else if (firefox)
            return (version >= 3.0);
    }
    else if (mac)
    {
        if (safari)
            return (version >= 2.0);
        else if (firefox)
            return (version >= 3.0);
    }

    return false;
}

/// <summary>
/// Convert an error code to HRESULT.
/// </summary>
function hres(iErr)
{
    return iErr + 0xffffffff + 1;
}

/// <summary>
/// Log off S-MIME control if it presents.
/// </summary>
function LogoffMime()
{
    try
    {
        if ((typeof (mimeLogoffE2k3) != "undefined" && null != mimeLogoffE2k3) && IsMimeCtlInst("MimeBhvr.MimeCtlVer"))
            mimeLogoffE2k3.Logoff();

        if ((typeof (mimeLogoffE2k7SP1) != "undefined" && null != mimeLogoffE2k7SP1) && IsMimeCtlInst("OwaSMime.MimeCtlVer"))
            mimeLogoffE2k7SP1.Logoff();

        if ((typeof (mimeLogoffE2k9) != "undefined" && null != mimeLogoffE2k9) && IsMimeCtlInst("OwaSMime2.MimeCtlVer"))
            mimeLogoffE2k9.Logoff();
    }
    catch (e)
    {
    }
}

/// <summary>
/// Add performance marker which can write ETW trace for clicking logon
/// </summary>
/// <param name="sItemName">Identify string to say start clicking logon</param>
function addPerfMarker(sItemName)
{
    try
    {
        if (window.msWriteProfilerMark)
        {
            window.msWriteProfilerMark(sItemName);
        }
    }
    catch (e)
    {
        // We don't care any exception caused by test code in product, swallow it
    }
}

//
// NOTE: flogon.js does not contain a call to stJS("flogon.js"). This is because flogon.js is loaded at logon time before uglobal.js
//

//-----------------------------------------------------------
// END flogon.js
//-----------------------------------------------------------

</script>
<script type="text/javascript">
	var a_fCAC = 0;
	var a_fEnbSMm = 0;
/// <summary>
/// Is Mime Control installed?
/// </summary>
function IsMimeCtlInst(progid)
{
	if (!a_fEnbSMm)
		return false;

	var oMimeVer = null;

	try 
	{ 
		oMimeVer = new ActiveXObject(progid); 
	}
	catch (e)
	{ 
	}

	if (oMimeVer != null)
		return true;
	else
		return false;
}

/// <summary>
/// Log off mime control if it presents
/// </summary>
function RndMimeCtl()
{
	if (IsMimeCtlInst("MimeBhvr.MimeCtlVer"))
		RndMimeCtlHlpr("MimeNSe2k3", "D801B381-B81D-47a7-8EC4-EFC111666AC0", "MIMEe2k3", "mimeLogoffE2k3");

	if (IsMimeCtlInst("OwaSMime.MimeCtlVer"))
		RndMimeCtlHlpr("MimeNSe2k7sp1", "833aa5fb-7aca-4708-9d7b-c982bf57469a", "MIMEe2k7sp1", "mimeLogoffE2k7SP1");

	if (IsMimeCtlInst("OwaSMime2.MimeCtlVer"))
		RndMimeCtlHlpr("MimeNSe2k9", "4F40839A-C1E5-47E3-804D-A2A17F42DA21", "MIMEe2k9", "mimeLogoffE2k9");
}

/// <summary>
/// Helper function to factor out the rendering of the S/MIME control.
/// </summary>
function RndMimeCtlHlpr(objid, classid, ns, id)
{
	document.write("<OBJECT id='" + objid + "' classid='CLSID:" + classid + "'></OBJECT>");
	document.write("<?IMPORT namespace='" + ns + "' implementation=#" + objid + ">");
	document.write("<" + ns + ":Logoff id='" + id + "' style='display:none'/>");
}

/// <summary>
/// Onload handler for logoff page - clear credentials
/// </summary>
function chkAuth()
{
	if (a_fCAC)
	{
		try
		{
			Owa.ExecCommand.execute(document, "ClearAuthenticationCache", false);
		}
		catch (e) {}
	}

	LogoffMime();
}

window.onload = chkAuth;
</script>
</head>
<body class="owaLgnBdy">

<script type="text/javascript">
	RndMimeCtl();
</script>

<table align="center" id="tblMain" cellpadding=0 cellspacing=0>
	<tr>
		<td colspan=3>
			<table cellspacing=0 cellpadding=0 class="tblLgn">
			<tr>
				<td class="lgnTL"><img src="data:image/gif;base64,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" alt=""></td>
				<td class="lgnTM"></td>
				<td class="lgnTR"><img src="data:image/gif;base64,R0lGODlhLQBzANUAAPb2+PDx9Ojp7vr6+/v7/Pz8/f39/vf3+fHy9e7u7snJyc3NzePj47W1tfT09+nq7/T09Pn5++rr8NjY2ezt8evr7PP09q6ur9LS0+7v86+vr/j4+sDAwO7u79XV1r6+v9fX2NHR0qSkpP7+/v///wAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACH5BAAAAAAALAAAAAAtAHMAAAb/QJJwSCwaj8ikcslsOp/QqHRKrVqv2Odoy+16v2AvU0Qum8/otEjD8XQM2yxzBGEsGpMCXO5MKEIEBXF8SyMKIAOChEwJDRWJI4tLCxgHBHuSSAwfDhGKmUcQFwiWBqBHIyIZnZ+nRCIUFhutrkIiEqQEkbVDIg+5u7wkvgEAusK2AsXHyCLKxsG8zsUD0bXTANXIw8/azd3WrtjewuPhp+bb6d/U56Dr5eDq8uzZ7pnw0vTx7fP99eT0/eNnz19BgPck5bu2T+BBggEZDnQYUVxDiQ8pJly00OJEjBXRXfSYEeRGQh1FfiQZ8t1IlSVZnuST0uVKmC3xvbQZE+dMYjk1dd7kmVPhTqE9if7MEtToUKRFOR51mhTqUixNpT6lGhXlVK1VuV69ktXrVrBdaX41GxbtWCtl1Z5lmxboWrlt6b6tEtfuXLx1md71mxfwXip9Bf8lHBjrYMWFGR+eAi8IADs=" alt=""></td>
			</tr>
			</table>
		</td>
	</tr>
	<tr>
		<td id="mdLft">&nbsp;</td>
		<td id="mdMid">
			<table class="mid">
				<tr><td><hr></td></tr>
				<tr><td id="tdMsg">
				You have successfully signed out of Outlook. To help protect your e-mail account, close all browser windows.				
				</td></tr>
				<tr><td><hr></td></tr>
								
			</table>
			<table class="mid tblConn">
				<tr>
					<td rowspan=2 align="right" class="tdConnImg"><img style="vertical-align:top" src="data:image/gif;base64,R0lGODlhFgAWAIAAAP///wAAACH5BAAAAAAALAAAAAAWABYAAAIUhI+py+0Po5y02ouz3rz7D4biVQAAOw==" alt=""></td>
					<td class="tdConn">Connected to Microsoft Exchange</td>
				</tr>
				<tr>
					<td class="tdCopy">&copy; 2012 Microsoft Corporation. All rights reserved.</td>
				</tr>
			</table>
		</td>		
		<td id="mdRt">&nbsp;</td>
	</tr>
	<tr>
		<td colspan=3>
			<table cellspacing=0 cellpadding=0 class="tblLgn">
			<tr>
				<td class="lgnBL"><img src="data:image/gif;base64,R0lGODlhyAE2APcAAP/4zf/65//pff/99v/76P/mPf/42v/53P/ldP/vpf/qiP/vqf/64P/oXf/86P/skf/63P/+9P/qhf/42Pb2+P/2zPr6+//lQf/pWf7cS//53v/43f/84f/mWv/+8v/kNP/lOf/20v/20P/lRf/76f/oTP/zuf/gNf/qjP/wpf/nef/lMv/51v/2zv/pVP/qdf/fMf/jbP/hOf/31P/cO//sjf/zwf/53//1wv/qef/eLv/51P/62v/oYf/40P/0xPDx9P/wrOjp7v/iPf/1yP/2yP/yuP/0xv/85fHZdP/oUf/yuv/85P/iYv/0vv/0wP/1yv/50v/3yv/+8P/lSv/yvP/slv/31v/unv/wqf/voP/sif/pcf/lTf/wrv/2xv/ysv/mUv/slP/lN//ytP/0u//oZP/oaf/pbf/vo//ztv/wsv/yv//xsP/wp//eLf/+7v/dRv/gMv/61//unP/mVv/2xP7dNf/1y//wtf/jQP7dV//og//ogP/3yf/ZQNLMsP/iRf/woePPe//ysP/umv/shv/2wv/rgP/tmP/xtv/rXf/aRf/61rWxn+vs8P/umP/rkf/pgunYjP/smv/tnP/rYv/77P/cQv/gLv/snr+6ov/gTf/nRf/wuP/fSf/yrcq/jf/rgv/yrP/hUf/54f/ulv/rWf/rlv/32P/mg//+7P/ulP/2wP/1zf/xuf/0t//aN//nif/zw//fLP/wnuXm7P/mNv/vr//iV////qSkpN7f5//++f/++//+/P/++v/++P///P/+9//98//99f/87v/98v/88P/99P/87//+9v/64//88f//+//65f/96//+/f/97P/87f/87P/97f//+v/64v/65P/97v/97//98f/98P/75f//+f/96v/86//86f//+P/88v/74f/74//75Pv7/P//9/z8/f/lNP/51f/tn/39/vT09/P09v//9v/rm//rfe7v8+Lj6uDh6P/xq//736+sofTkld/cz83Dlv/1vv7+/v///f///yH5BAAAAAAALAAAAADIATYAAAj/AP8JFNjPAoVdyyJEWMZwGTp04iJKnBjRm0Vv1jJac7bRmUePwkKKDOmvpMmT/nSpVHlyJcqXMGPGXEmzps2bOHPq3MnT5sto0UwCPRlUptGjL3/9Cql0qdKgQ5EKhQq0asmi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" alt=""></td>
				<td class="lgnBM"></td>
				<td class="lgnBR"><img src="data:image/gif;base64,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" alt=""></td>
			</tr>
			</table>
		</td>
	</tr>
</table>
</body>
</html>
