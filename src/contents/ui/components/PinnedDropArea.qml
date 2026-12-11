import QtQuick

// Handles external file/folder drops and internal drag-reordering on Pinned.
DropArea {
    id: dropArea

    property var targetListView: null
    property bool searchActive: false
    property string dropTargetPath: ""
    property bool dropAfterTarget: false

    signal movePinnedRequested(string sourcePath, string targetPath, bool placeAfter)
    signal reorderBlocked()
    signal droppedUrlsReceived(var urls)

    function _listPointFor(drag) {
        if (!targetListView) return null
        return targetListView.mapFromItem(dropArea, drag.x, drag.y)
    }

    function _isOverList(listPoint) {
        return Boolean(
            listPoint
            && targetListView
            && listPoint.x >= 0
            && listPoint.y >= 0
            && listPoint.x <= targetListView.width
            && listPoint.y <= targetListView.height
        )
    }

    function updateInsertionTarget(drag) {
        const sourcePath = drag.source
            ? String(drag.source.pinnedDragPath || "")
            : ""
        if (!sourcePath || !targetListView || dropArea.searchActive) {
            dropTargetPath = ""
            return
        }

        const listPoint = _listPointFor(drag)
        const contentPoint = targetListView.mapToItem(
            targetListView.contentItem,
            listPoint.x,
            listPoint.y
        )
        const targetIndex = targetListView.indexAt(contentPoint.x, contentPoint.y)
        if (targetIndex < 0) {
            dropTargetPath = ""
            return
        }

        const targetItem = targetListView.model.get(targetIndex)
        const targetDelegate = targetListView.itemAtIndex(targetIndex)
        if (!targetDelegate || targetItem.display_path === sourcePath) {
            dropTargetPath = ""
            return
        }

        dropTargetPath = targetItem.display_path
        dropAfterTarget = contentPoint.y >= targetDelegate.y + targetDelegate.height / 2
    }

    function acceptPinnedDrop(drag) {
        const overList = _isOverList(_listPointFor(drag))
        const isInternalPinnedDrag = drag.source
            && Boolean(drag.source.pinnedDragPath)
        const isTemporaryFolderZip = drag.source
            && Boolean(drag.source.temporaryFolderZip)

        drag.accepted = overList
            && !isTemporaryFolderZip
            && (drag.hasUrls || isInternalPinnedDrag)
        if (drag.accepted) {
            drag.accept(Qt.CopyAction)
        }
    }

    onEntered: function(drag) {
        acceptPinnedDrop(drag)
        updateInsertionTarget(drag)
    }

    onPositionChanged: function(drag) {
        acceptPinnedDrop(drag)
        updateInsertionTarget(drag)
    }

    onExited: dropTargetPath = ""

    onDropped: function(drop) {
        const listPoint = _listPointFor(drop)
        if (!_isOverList(listPoint)) return

        const sourcePath = drop.source
            ? String(drop.source.pinnedDragPath || "")
            : ""
        if (sourcePath) {
            if (dropArea.searchActive) {
                dropTargetPath = ""
                drop.accept(Qt.CopyAction)
                dropArea.reorderBlocked()
                return
            }
            updateInsertionTarget(drop)
            const targetPath = dropTargetPath
            const placeAfter = dropAfterTarget
            const contentPoint = targetListView.mapToItem(
                targetListView.contentItem,
                listPoint.x,
                listPoint.y
            )
            const targetIndex = targetListView.indexAt(contentPoint.x, contentPoint.y)
            if (targetIndex >= 0) {
                const targetItem = targetListView.model.get(targetIndex)
                dropArea.movePinnedRequested(
                    sourcePath,
                    targetPath || targetItem.display_path,
                    placeAfter
                )
            }
            dropTargetPath = ""
            drop.accept(Qt.CopyAction)
            return
        }

        if (drop.hasUrls) {
            drop.accept(Qt.CopyAction)
            dropArea.droppedUrlsReceived(drop.urls)
        }
    }
}
