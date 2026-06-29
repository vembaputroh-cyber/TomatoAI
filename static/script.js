const input=document.getElementById("fileInput");

const preview=document.getElementById("preview");

input.onchange=function(){

const file=input.files[0];

preview.src=URL.createObjectURL(file);

preview.style.display="block";

}