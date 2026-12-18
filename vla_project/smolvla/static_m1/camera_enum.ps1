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
$target=@($devices | Where-Object { $_.Path -match 'vid_05a3&pid_9230(?:[&#]|$)' } | Select-Object Index,Path)
ConvertTo-Json -InputObject $target -Depth 3 -Compress
