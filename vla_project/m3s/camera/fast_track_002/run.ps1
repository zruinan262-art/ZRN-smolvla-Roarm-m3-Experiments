param([string]$Publisher, [string]$OutputDir, [string]$Encoding, [switch]$Controls, [switch]$KeepPreview, [string]$PreviewSize, [switch]$MinZoom, [string]$ProbeSizes)
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$ErrorActionPreference='Stop'
Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
public class CameraEnum {
    [ComImport, Guid("29840822-5B84-11D0-BD3B-00A0C911CE86"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface ICreateDevEnum {
        [PreserveSig] int CreateClassEnumerator(ref Guid category, out IEnumMoniker result, int flags);
    }
    [ComImport, Guid("55272A00-42CB-11CE-8135-00AA004BB851"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IPropertyBag {
        [PreserveSig] int Read([MarshalAs(UnmanagedType.LPWStr)] string key, [MarshalAs(UnmanagedType.Struct)] out object value, IntPtr err);
        [PreserveSig] int Write([MarshalAs(UnmanagedType.LPWStr)] string key, [MarshalAs(UnmanagedType.Struct)] ref object value);
    }
    [ComImport, Guid("C6E13360-30AC-11D0-A18C-00A0C9118956"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IVideoProcAmp {
        [PreserveSig] int GetRange(int p,out int min,out int max,out int step,out int def,out int flags);
        [PreserveSig] int Set(int p,int value,int flags);
        [PreserveSig] int Get(int p,out int value,out int flags);
    }
    [ComImport, Guid("C6E13370-30AC-11D0-A18C-00A0C9118956"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface ICameraControl {
        [PreserveSig] int GetRange(int p,out int min,out int max,out int step,out int def,out int flags);
        [PreserveSig] int Set(int p,int value,int flags);
        [PreserveSig] int Get(int p,out int value,out int flags);
    }
    public class Control {
        public int? PreviousValue, PreviousMode, SetStatus;
        public string Name;
        public int RangeStatus, ReadStatus, Min, Max, Step, Default, Capabilities, Value, Mode;
    }
    public static List<Control> ReadControls(string path, bool minZoom) {
        var output = new List<Control>();
        var moniker = List().Find(row => row.Path == path).Moniker;
        var filterId=new Guid("56A86895-0AD4-11CE-B03A-0020AF0BA770");
        object filter;
        moniker.BindToObject(null,null,ref filterId,out filter);
        try {
            var image=filter as IVideoProcAmp;
            var lens=filter as ICameraControl;
            foreach (var name in new [] {"Brightness","WhiteBalance","Gain","Exposure","Focus","Zoom","Pan","Tilt"}) {
                var item=new Control {Name=name,RangeStatus=unchecked((int)0x80004002),ReadStatus=unchecked((int)0x80004002)};
                if (name=="Brightness" || name=="WhiteBalance" || name=="Gain") {
                    int id=name=="Brightness" ? 0 : name=="WhiteBalance" ? 7 : 9;
                    if(image!=null) {
                        item.RangeStatus=image.GetRange(id,out item.Min,out item.Max,out item.Step,out item.Default,out item.Capabilities);
                        item.ReadStatus=image.Get(id,out item.Value,out item.Mode);
                    }
                } else if(lens!=null) {
                    int id = name=="Pan" ? 0 : name=="Tilt" ? 1 : name=="Zoom" ? 3 : name=="Exposure" ? 4 : 6;
                    item.RangeStatus=lens.GetRange(id,out item.Min,out item.Max,out item.Step,out item.Default,out item.Capabilities);
                    item.ReadStatus=lens.Get(id,out item.Value,out item.Mode);
                    if (minZoom && name=="Zoom" && item.RangeStatus==0 && item.ReadStatus==0 &&
                        (item.Capabilities & 2)!=0 && item.Value!=item.Min) {
                        item.PreviousValue=item.Value;
                        item.PreviousMode=item.Mode;
                        item.SetStatus=lens.Set(id,item.Min,2);
                        item.ReadStatus=lens.Get(id,out item.Value,out item.Mode);
                    }
                }
                output.Add(item);
            }
        } finally { Marshal.ReleaseComObject(filter); }
        return output;
    }
    public class Item { public int Index; public string Name; public string Path; internal IMoniker Moniker; }
    public static List<Item> List() {
        var list=new List<Item>();
        var cat=new Guid("860BB310-5D01-11D0-BD3B-00A0C911CE86");
        var bagId=new Guid("55272A00-42CB-11CE-8135-00AA004BB851");
        var e=(ICreateDevEnum)Activator.CreateInstance(Type.GetTypeFromCLSID(new Guid("62BE5D10-60EB-11D0-BD3B-00A0C911CE86")));
        IEnumMoniker entries;
        if(e.CreateClassEnumerator(ref cat,out entries,0)!=0) return list;
        var row=new IMoniker[1];
        while(entries.Next(1,row,IntPtr.Zero)==0) {
            object bag,name=null,path=null;
            try {
                row[0].BindToStorage(null,null,ref bagId,out bag);
                var p=(IPropertyBag)bag;
                p.Read("FriendlyName",out name,IntPtr.Zero);
                p.Read("DevicePath",out path,IntPtr.Zero);
            } catch(COMException) {}
            list.Add(new Item { Index=list.Count,Name=name as string,Path=path as string, Moniker=row[0] });
        }
        return list;
    }
}
'@
$devices=@([CameraEnum]::List())
ConvertTo-Json -InputObject $devices -Depth 4
$target=@($devices | Where-Object { $_.Path -match 'vid_05a3&pid_9230(?:[&#]|$)' })
if ($target.Count -ne 1) { Write-Output 'CAM-001_NOT_UNIQUELY_CONNECTED'; exit 3 }
if ($Controls) {
  ConvertTo-Json -InputObject ([CameraEnum]::ReadControls($target[0].Path, [bool]$MinZoom)) -Depth 4 |
    Set-Content -Encoding UTF8 -LiteralPath (Join-Path $OutputDir 'controls.json')
}
if ($Publisher) {
  $root='F:\VLA_Resources\Camera\CAM-001'
  $publisherOptions = @()
  if ($KeepPreview -and $Encoding -eq "preview") { $publisherOptions += "--keep-open" }
  if ($PreviewSize -and $Encoding -eq "preview") { $publisherOptions += @("--size", $PreviewSize) }
  if ($ProbeSizes -and $Encoding -eq "fov") { $publisherOptions += $ProbeSizes.Split(",") }
  & "$root\Software\win-camera-env\Scripts\python.exe" -B $Publisher "$($target[0].Index)" "$($target[0].Path)" $OutputDir $Encoding @publisherOptions
  exit $LASTEXITCODE
}
